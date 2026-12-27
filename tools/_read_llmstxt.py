# -*- coding: utf-8 -*-
"""读 llms-txt-hub 的提交规范、数据结构、上版 PR 改法与「international」分类含义。"""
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

print('===== 仓库根目录 =====')
c, t = api('/repos/%s/contents?ref=main' % R, T)
print([x.get('name') for x in (t if isinstance(t, list) else [])])

for fn in ['CONTRIBUTING.md', 'README.md']:
    c, body = raw('%s/main/%s' % (R, fn), T)
    print('\n' + '#' * 22, fn, 'HTTP', c)
    print((body or '')[:2600])

print('\n===== 上版 PR #3429 改了什么 =====')
c, files = api('/repos/%s/pulls/3429/files' % R, T)
for f in (files if isinstance(files, list) else []):
    print('FILE:', f.get('filename'), '+%s/-%s' % (f.get('additions'), f.get('deletions')))
    print((f.get('patch') or '')[:1600])
