# -*- coding: utf-8 -*-
"""用「同配置克隆」对照实验找 Glama 收录的第四个判据。

思路：拿一个已收录样本（如 06ketan/slideshot）的确切配置，
在我们自己的仓库里补齐所有可移植的部分，看还差什么。
先做全面差异扫描：把已收录样本与我们的仓库逐项对比（README 结构、
根目录文件、GitHub 元数据 topics/description、仓库可见性等）。
"""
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
SAMPLES = ['06ketan/slideshot', 'LaserFocused-ee/ai-docs-mcp', 'ain3sh/search-context']
OURS = 'feng20100326/obscure-knowledge'


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok):
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=60)
            return json.loads(r.read().decode())
        except Exception:
            pass
    return {}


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


def main():
    tok = gh_token()
    print('########## A. GitHub 仓库元数据对比 ##########')
    for repo in SAMPLES + [OURS]:
        d = api('/repos/%s' % repo, tok)
        if not d:
            print('  %s -> 取不到' % repo)
            continue
        print('  %s' % repo)
        print('     description=%s' % (d.get('description') or '无')[:70])
        print('     topics=%s' % (d.get('topics') or '无'))
        print('     homepage=%s  size=%sKB  fork=%s' % (
            d.get('homepage'), (d.get('size') or 0) // 1024, d.get('fork')))
        print('     license=%s  archived=%s  stars=%s' % (
            (d.get('license') or {}).get('spdx_id'), d.get('archived'), d.get('stargazers_count')))

    print()
    print('########## B. README 关键标记对比 ##########')
    for repo in SAMPLES + [OURS]:
        c, rm = raw('%s/HEAD/README.md' % repo, tok)
        if not rm:
            continue
        marks = {
            'mcpServers块': '"mcpServers"' in rm,
            'npx': bool(re.search(r'\bnpx\s', rm)),
            'uvx': bool(re.search(r'\buvx\s', rm)),
            'npm install': 'npm install' in rm,
            'glama链接': 'glama.ai' in rm.lower(),
            'registry链接': 'registry.modelcontextprotocol.io' in rm.lower(),
            '安装标题': bool(re.search(r'#+.*[Ii]nstall', rm)),
            'Claude提到': 'Claude' in rm,
            '许可证章节': bool(re.search(r'#+.*[Ll]icense', rm)),
            '徽章badge': 'img.shields.io' in rm,
        }
        print('  %-38s len=%-8d %s' % (repo, len(rm),
                                        ' '.join('%s=%s' % (k, 'Y' if v else '-') for k, v in marks.items())))

    print()
    print('########## C. 根目录文件全集对比 ##########')
    for repo in SAMPLES + [OURS]:
        tree = api('/repos/%s/git/trees/HEAD' % repo, tok)
        names = sorted(x['path'] for x in tree.get('tree', []) if '/' not in x['path'])
        print('  %-38s %s' % (repo, ', '.join(names[:16])))

    print()
    print('########## D. Glama 页面上它展示了什么（对比我们的缺失）##########')
    for repo in SAMPLES[:2]:
        c, b = None, ''
        for o in OPENERS:
            try:
                r = o.open(u.Request('https://glama.ai/mcp/servers/' + repo,
                                     headers={'User-Agent': UA}), timeout=60)
                b = r.read().decode('utf-8', 'ignore')
                c = r.getcode()
                break
            except Exception:
                pass
        if c != 200:
            continue
        # 找页面上的分类标签
        cats = set(re.findall(r'"([A-Z][A-Za-z &/-]{3,28})","[a-z]+-[a-z]+"', b))
        print('  %s -> 页面显示的分类标签样例: %s' % (repo, list(cats)[:6]))


if __name__ == '__main__':
    main()
