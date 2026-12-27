# -*- coding: utf-8 -*-
"""找 llms-txt-hub 的条目 schema、大小校验脚本、以及带分册(volumes)的示例条目。"""
import json
import ssl
import subprocess
import sys
import urllib.request as u
import urllib.error

sys.stdout.reconfigure(encoding='utf-8')
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
           u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX))]


def tok():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, t):
    h = {'Authorization': 'Bearer ' + t, 'User-Agent': 'dsh',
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


def raw(path, t):
    h = {'User-Agent': 'dsh', 'Authorization': 'Bearer ' + t}
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://raw.githubusercontent.com/' + path, headers=h), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


T = tok()
R = 'thedaviddias/llms-txt-hub'

# ① scripts 目录里哪个脚本做大小校验
c, tree = api('/repos/%s/git/trees/main?recursive=1' % R, T)
paths = [x['path'] for x in (tree.get('tree') or [])]
print('tree 条目', len(paths))
print('含 check/valid/size 的脚本:')
for p in paths:
    lp = p.lower()
    if p.startswith('scripts/') and any(k in lp for k in ('check', 'valid', 'size', 'llms')):
        print('   ', p)
print()
print('packages/content 相关:')
for p in paths:
    if p.startswith('packages/content/') and (p.endswith('.ts') or p.endswith('.json') or p.endswith('.tsx')):
        print('   ', p)

# ② 找带 llmsFullUrl 且指向多卷的示例
c, listing = api('/repos/%s/contents/packages/content/data/websites?ref=main' % R, T)
files = listing if isinstance(listing, list) else []
print('\nwebsites 条目文件数:', len(files))
sample = [f.get('name') for f in files[:5]]
print('样例文件名:', sample)
