# -*- coding: utf-8 -*-
"""取 allowedCategories 全表 + 找到做 llms.txt 体积检查的那个 workflow/脚本。"""
import json
import re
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

c, body = raw('%s/main/scripts/validate-websites.ts' % R, T)
lines = (body or '').split('\n')
print('===== allowedCategories =====')
print('\n'.join(lines[15:36]))

c, tree = api('/repos/%s/git/trees/main?recursive=1' % R, T)
paths = [x['path'] for x in (tree.get('tree') or [])]
print('\n===== .github/workflows =====')
for p in paths:
    if p.startswith('.github/workflows/'):
        print('   ', p)

print('\n===== 含体积上限的文件 =====')
cands = [p for p in paths if p.startswith(('.github/workflows/', 'scripts/', 'packages/content/'))
         and p.endswith(('.yml', '.yaml', '.ts', '.js', '.mjs', '.sh'))]
hits = []
for p in cands:
    c, t = raw('%s/main/%s' % (R, p), T)
    if c != 200 or not t:
        continue
    tl = t.lower()
    if ('1048576' in tl or '1_048_576' in tl or 'mib' in tl or 'maxsize' in tl
            or ('size' in tl and 'limit' in tl)):
        for i, l in enumerate(t.split('\n')):
            ll = l.lower()
            if any(k in ll for k in ('1048576', '1_048_576', 'mib', 'maxsize', 'max_size',
                                     'size_limit', 'sizelimit', '> 1', 'limit')):
                hits.append('%s:%d: %s' % (p, i + 1, l.strip()[:160]))
print('\n'.join(hits[:40]) if hits else '(未在常见脚本里找到；可能在 apps/ 或 CI 脚本里)')
