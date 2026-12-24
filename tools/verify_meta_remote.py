# -*- coding: utf-8 -*-
"""验证远端仓库元数据与文件是否全部就位（用 contents API —— 目录站的读取路径）。"""
import json
import ssl
import subprocess
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
REPO = 'feng20100326/obscure-knowledge'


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
    print('=== 1. 仓库元数据 ===')
    d = api('/repos/%s' % REPO, tok)
    if isinstance(d, dict) and d.get('description'):
        print('  description:', d['description'][:110])
        print('  提到 MCP:', 'MCP' in d['description'])
        print('  提到数字:', '10378' in d['description'] or '10' in d['description'])
        print('  homepage:', d.get('homepage'))
        print('  topics:', len(d.get('topics') or []), '个')

    print()
    print('=== 2. 根目录文件（目录站判据）===')
    tree = api('/repos/%s/git/trees/HEAD' % REPO, tok)
    root = sorted(x['path'] for x in tree.get('tree', []) if '/' not in x['path'])
    print('  ', ', '.join(root))
    checks = {
        '根 package.json': 'package.json' in root,
        'package-lock.json': 'package-lock.json' in root,
        'CLAUDE.md': 'CLAUDE.md' in root,
        'glama.json': 'glama.json' in root,
        '.mcp.json': '.mcp.json' in root,
    }
    for k, v in checks.items():
        print('  %-22s %s' % (k, '✓' if v else '✗'))

    print()
    print('=== 3. README 可读性（contents API，目录站的读取路径）===')
    d = api('/repos/%s/contents/README.md' % REPO, tok)
    if isinstance(d, dict):
        size = d.get('size', 0)
        enc = d.get('encoding')
        content = d.get('content') or ''
        print('  size=%d (%.2f MB)  encoding=%s  content长度=%d' % (
            size, size / 1024 / 1024, enc, len(content)))
        if content:
            import base64
            txt = base64.b64decode(content).decode('utf-8', 'ignore')
            print('  含 mcpServers:', '"mcpServers"' in txt)
            print('  含 glama 链接:', 'glama.ai/mcp/servers/feng20100326/obscure-knowledge' in txt)
            print('  含 registry 链接:', 'registry.modelcontextprotocol.io' in txt)
            i = txt.find('```json')
            print('  首个 json 块位置:', i)


if __name__ == '__main__':
    main()
