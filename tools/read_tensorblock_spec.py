# -*- coding: utf-8 -*-
"""读 TensorBlock 的「Add or Improve an Entry」规范与 docs 分类文件结构。"""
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
    print('########## A. README 的 Add or Improve an Entry 段 ##########')
    c, rm = raw('%s/HEAD/README.md' % REPO, tok)
    if c == 200:
        i = rm.find('## Add or Improve an Entry')
        j = rm.find('## Browse by Category')
        print(rm[i:j if j > i else i + 2600])

    print()
    print('########## B. docs 分类文件 ##########')
    c2, tree = api('/repos/%s/git/trees/HEAD?recursive=1' % REPO, tok)
    docs = [x['path'] for x in tree.get('tree', []) if x['path'].startswith('docs/') and x['path'].endswith('.md')]
    print('  docs/*.md 共 %d 个:' % len(docs))
    for p in docs[:26]:
        print('   ', p)

    print()
    print('########## C. 找一个「知识/搜索」类文件看条目格式 ##########')
    for cand in docs:
        if any(k in cand.lower() for k in ('knowledge', 'search', 'research', 'data', 'web')):
            cc, body = raw('%s/HEAD/%s' % (REPO, cand), tok)
            if cc == 200 and body:
                print('  --- %s (%d bytes) ---' % (cand, len(body)))
                print('  ', body[:1500].replace('\n', '\n  '))
                print()
                break


if __name__ == '__main__':
    main()
