# -*- coding: utf-8 -*-
"""确认远端仓库根目录的 package.json 与 mcp/server.json 重试逻辑已生效。"""
import json
import ssl
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
BASE = 'https://raw.githubusercontent.com/feng20100326/obscure-knowledge/main/'


def get(path):
    for o in OPENERS:
        try:
            r = o.open(u.Request(BASE + path, headers={'User-Agent': 'dsh'}), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    print('=== 1. 远端根 package.json（Glama 的第二个判据）===')
    c, b = get('package.json')
    print('  HTTP', c)
    if c == 200:
        try:
            j = json.loads(b)
            print('  name=%s version=%s workspaces=%s' % (j.get('name'), j.get('version'), j.get('workspaces')))
            print('  scripts:', list((j.get('scripts') or {}).keys()))
        except Exception as e:
            print('  JSON err', e)

    print()
    print('=== 2. 远端 mcp/server.mjs 的重试逻辑 ===')
    c, b = get('mcp/server.mjs')
    print('  HTTP', c)
    if c == 200:
        print('  含 fetchRetry 定义:', 'async function fetchRetry' in b)
        print('  含重试提示日志:', '[obscure] fetch 失败' in b)
        import re
        n = len(re.findall(r'await fetchRetry\(', b))
        print('  fetchRetry 调用点:', n)
        m = re.search(r'async function fetchRetry.*?\n\}', b, re.S)
        if m:
            print('  --- helper ---')
            print('  ' + m.group(0)[:700].replace('\n', '\n  '))

    print()
    print('=== 3. 远端 README 的 mcpServers 块 ===')
    c, b = get('README.md')
    if c == 200:
        i = b.find('```json')
        print('  json 块位置:', i, '| 含 mcpServers:', 'mcpServers' in b[i:i + 400] if i > 0 else False)


if __name__ == '__main__':
    main()
