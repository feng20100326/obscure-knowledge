# -*- coding: utf-8 -*-
"""在 TensorBlock 的 knowledge-management--memory.md 分类页准备我们的条目。"""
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
REPO = 'TensorBlock/awesome-mcp-servers'
TARGET = 'docs/knowledge-management--memory.md'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'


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
            r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=90)
            return r.getcode(), json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, {}
        except Exception:
            pass
    return None, {}


def raw(path, tok):
    h = {'User-Agent': 'dsh', 'Authorization': 'Bearer ' + tok}
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://raw.githubusercontent.com/' + path, headers=h), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    c, body = raw('%s/HEAD/%s' % (REPO, TARGET), tok)
    if c != 200:
        print('取不到', TARGET, c)
        return
    print('=== %s (%d bytes) ===' % (TARGET, len(body)))
    print(body[:3000])

    print()
    print('=== 查重 ===')
    for kw in ('obscure', 'feng20100326', '偏门', 'knowledge志'):
        print('  %-14s %s' % (kw, kw.lower() in body.lower()))

    print()
    print('=== 条目数与尾部 ===')
    lines = body.split('\n')
    entries = [l for l in lines if l.strip().startswith('- [')]
    print('  条目数:', len(entries))
    for e in entries[:3]:
        print('   ', e[:150])
    print('   ...')
    for e in entries[-3:]:
        print('   ', e[:150])


if __name__ == '__main__':
    main()
