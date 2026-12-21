# -*- coding: utf-8 -*-
"""读取 punkpeye/awesome-mcp-servers 的贡献规范与分类结构，为提 PR 做准备。"""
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


def fetch(url, tok=None):
    h = {'User-Agent': 'dsh'}
    if tok:
        h['Authorization'] = 'Bearer ' + tok
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers=h), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    c, contrib = fetch('https://raw.githubusercontent.com/punkpeye/awesome-mcp-servers/main/CONTRIBUTING.md', tok)
    print('########## CONTRIBUTING (full) ##########')
    print(contrib[:5000] if c == 200 else contrib[:500])

    c, readme = fetch('https://raw.githubusercontent.com/punkpeye/awesome-mcp-servers/main/README.md', tok)
    print()
    print('########## README 结构（章节标题）##########')
    if c == 200:
        for line in readme.split('\n'):
            if line.startswith('#'):
                print('  ', line[:110])

        print()
        print('########## Search & Web 段落尾部样例 ##########')
        i = readme.find('### 🔍 Search & Web')
        if i < 0:
            i = readme.find('Search & Web')
        if i >= 0:
            seg = readme[i:i+9000]
            lines = seg.split('\n')
            print('\n'.join(lines[:3]))
            print('   ...')
            # 找段落末尾
            for j, l in enumerate(lines):
                if l.startswith('### ') and j > 3:
                    print('\n'.join(lines[max(0, j - 8):j + 2]))
                    break

    print()
    print('########## 查重：README 里是否已有我们 ##########')
    if c == 200:
        for kw in ('obscure', 'feng20100326', '偏门'):
            print('  %s -> %s' % (kw, kw.lower() in readme.lower()))


if __name__ == '__main__':
    main()
