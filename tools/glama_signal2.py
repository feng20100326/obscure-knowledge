# -*- coding: utf-8 -*-
"""查样本仓库的 .mcp.json 内容（Glama 收录信号），并检查我们缺什么。"""
import base64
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
            return r.getcode(), json.loads(r.read().decode())
        except Exception:
            pass
    return None, {}


def show(repo, path, tok, limit=1200):
    c, d = api('/repos/%s/contents/%s' % (repo, path), tok)
    if c != 200 or not isinstance(d, dict):
        print('  %-16s -> HTTP %s' % (path, c))
        return
    txt = base64.b64decode(d['content']).decode('utf-8', 'ignore')
    print('  --- %s (%d bytes) ---' % (path, len(txt)))
    print('   ', txt[:limit].replace('\n', '\n    '))
    print()


def main():
    tok = gh_token()
    sample = 'alchemyleads-seo/alchemyagent-claude-plugin'
    ours = 'feng20100326/obscure-knowledge'

    print('########## A. 样本仓库根目录关键文件 ##########')
    for f in ('.mcp.json', 'README.md', '.claude-plugin/plugin.json'):
        show(sample, f, tok, 900)

    print('########## B. 样本仓库的 Glama 页：install 配置从哪来 ##########')
    c, b = None, ''
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://glama.ai/mcp/servers/alchemyleads-seo/alchemyagent-claude-plugin',
                                 headers={'User-Agent': 'Mozilla/5.0'}), timeout=60)
            b = r.read().decode('utf-8', 'ignore')
            c = r.getcode()
            break
        except Exception:
            pass
    print('  Glama 页 HTTP', c, 'len', len(b))
    if b:
        import re
        # 找安装命令
        for pat in (r'"command\\?":\\?"([^"\\]{1,120})',
                    r'"args\\?":\[([^\]]{1,200})\]',
                    r'npx\s+[a-z0-9@/._-]+'):
            found = set(re.findall(pat, b))
            if found:
                print('   ', pat[:24], '->', list(found)[:6])

    print('########## C. 我们仓库根目录现状 ##########')
    for f in ('.mcp.json', 'mcp/.mcp.json', 'mcp/server.json', 'package.json'):
        show(ours, f, tok, 500)


if __name__ == '__main__':
    main()
