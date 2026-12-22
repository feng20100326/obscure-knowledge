# -*- coding: utf-8 -*-
"""攻 Glama 的收录信号：对比多个已收录 server 的仓库根目录特征，
找出我们仓库缺什么（README 里的安装命令？根目录 server.json？mcp.json？）。"""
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

SAMPLES = [
    ('06ketan/medium-ops', '06ketan/medium-ops'),
    ('06ketan/slideshot', '06ketan/slideshot'),
    ('00Para/noid-ai-wallet', '00Para/noid-ai-wallet'),
    ('007-cloud-star/metaworkbench-mcp', '007-cloud-star/metaworkbench-mcp'),
]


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


def raw(path, tok):
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh'}
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://raw.githubusercontent.com/' + path, headers=h), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    print('########## A. 各样本仓库根目录特征 ##########')
    for repo, slug in SAMPLES:
        tree = api('/repos/%s/git/trees/HEAD' % repo, tok)
        names = [x['path'] for x in tree.get('tree', [])]
        root_files = [n for n in names if '/' not in n]
        print('  %s' % repo)
        print('     根目录:', ', '.join(sorted(root_files)[:14]))
        # README 是否含安装命令
        c, rm = raw('%s/HEAD/README.md' % repo, tok)
        if rm:
            has_npx = bool(re.search(r'\bnpx\s+[a-z0-9@/._-]+', rm, re.I))
            has_uvx = bool(re.search(r'\buvx\s+[a-z0-9@/._-]+', rm, re.I))
            has_mcpjson = '.mcp.json' in rm
            has_serverjson = 'server.json' in rm
            has_glama = 'glama.ai' in rm.lower()
            print('     README: npx=%s uvx=%s .mcp.json=%s server.json=%s glama链接=%s len=%d'
                  % (has_npx, has_uvx, has_mcpjson, has_serverjson, has_glama, len(rm)))

    print()
    print('########## B. 我们仓库的对应特征 ##########')
    repo = 'feng20100326/obscure-knowledge'
    tree = api('/repos/%s/git/trees/HEAD' % repo, tok)
    names = [x['path'] for x in tree.get('tree', [])]
    root_files = [n for n in names if '/' not in n]
    print('  根目录:', ', '.join(sorted(root_files)[:20]))
    c, rm = raw('%s/HEAD/README.md' % repo, tok)
    if rm:
        print('     README: npx=%s uvx=%s .mcp.json=%s server.json=%s glama链接=%s len=%d' % (
            bool(re.search(r'\bnpx\s+[a-z0-9@/._-]+', rm, re.I)),
            bool(re.search(r'\buvx\s+[a-z0-9@/._-]+', rm, re.I)),
            '.mcp.json' in rm, 'server.json' in rm, 'glama.ai' in rm.lower(), len(rm)))
        i = rm.find('glama.ai')
        if i > 0:
            print('     Glama 链接上下文:', re.sub(r'<[^>]+>', ' ', rm[max(0, i - 150):i + 150]).strip()[:250])


if __name__ == '__main__':
    main()
