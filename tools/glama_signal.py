# -*- coding: utf-8 -*-
"""查 Glama 已收录的 MCPB 样本仓库结构，反推 Glama 靠什么信号收录。"""
import json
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


def main():
    tok = gh_token()
    repo = 'alchemyleads-seo/alchemyagent-claude-plugin'
    print('########## A. 样本仓库根目录结构 ##########')
    tree = api('/repos/%s/git/trees/HEAD?recursive=1' % repo, tok)
    paths = [x['path'] for x in tree.get('tree', [])]
    print('  文件数:', len(paths))
    for p in paths[:40]:
        print('   ', p)

    print()
    print('########## B. 根目录的 server.json / package.json 内容 ##########')
    for f in ('server.json', 'package.json', '.mcp.json', 'README.md'):
        c, d = api('/repos/%s/contents/%s' % (repo, f), tok)
        if c == 200 and isinstance(d, dict):
            import base64
            txt = base64.b64decode(d['content']).decode('utf-8', 'ignore')
            print('  --- %s (%d bytes) ---' % (f, len(txt)))
            print('   ', txt[:900].replace('\n', '\n    '))
            print()

    print('########## C. 我们仓库的对应文件 ##########')
    for f in ('server.json', 'package.json', '.mcp.json'):
        c, d = api('/repos/feng20100326/obscure-knowledge/contents/%s' % f, tok)
        print('  %-16s -> HTTP %s' % (f, c))


if __name__ == '__main__':
    main()
