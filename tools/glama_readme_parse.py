# -*- coding: utf-8 -*-
"""定位 Glama 收录的真实判据：读已收录样本的 README 安装段，看 Glama 从哪提取配置；
同时检查我们 README 里 glama.json 标记块为何没被解析出来。"""
import json
import re
import ssl
import subprocess
import urllib.request as u
import urllib.error

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'

SAMPLES = ['ChenLiangChong/knowledgeGraph', 'LaserFocused-ee/ai-docs-mcp',
           'DerDoPhil/crypto-knowledge', 'IcaroMouraDEV/optcg-knowledge-mcp']


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def raw(path, tok=None):
    h = {'User-Agent': 'dsh'}
    if tok:
        h['Authorization'] = 'Bearer ' + tok
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://raw.githubusercontent.com/' + path, headers=h), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def get(url):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    print('########## A. 已收录样本的 README 安装段原文 ##########')
    for repo in SAMPLES:
        c, rm = raw('%s/HEAD/README.md' % repo, tok)
        if not rm:
            print('  %s -> 读不到' % repo)
            continue
        m = re.search(r'(##+[^\n]*[Ii]nstall[^\n]*)', rm)
        print('  --- %s (README %d bytes) ---' % (repo, len(rm)))
        if m:
            seg = rm[m.start():m.start() + 700]
            print('   ', seg.replace('\n', '\n    ')[:700])
        else:
            # 找 json 代码块
            m2 = re.search(r'```json[\s\S]{0,500}', rm)
            if m2:
                print('   ', m2.group(0)[:500].replace('\n', '\n    '))
        print()

    print('########## B. Glama 页面上显示的安装配置（对比样本）##########')
    for slug in SAMPLES[:3]:
        c, b = get('https://glama.ai/mcp/servers/' + slug)
        if c != 200:
            continue
        cmds = set(re.findall(r'"(?:command|installCommand|runCommand|args)":"([^"]{1,90})"', b))
        if cmds:
            print('  %s -> %s' % (slug, list(cmds)[:6]))
        else:
            print('  %s -> 页面里无 command 字段' % slug)

    print()
    print('########## C. 我们 README 的 mcp-install 标记块现状 ##########')
    c, rm = raw('feng20100326/obscure-knowledge/HEAD/README.md', tok)
    if rm:
        i = rm.find('mcp-install')
        print('  找到标记:', i > 0, '| README 总长', len(rm))
        if i > 0:
            seg = rm[max(0, i - 200):i + 1400]
            print(seg[:1500])
        else:
            print('  --- 前 1200 字 ---')
            print(rm[:1200])


if __name__ == '__main__':
    main()
