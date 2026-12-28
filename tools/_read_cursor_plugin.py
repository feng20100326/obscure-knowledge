# -*- coding: utf-8 -*-
"""读 cursor/community-plugins 的扫描器代码与既有「请求收录」issue 的范式，
以便写出他们能识别的 .cursor-plugin/plugin.json + mcp.json，并按他们的方式请求收录。
"""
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
R = 'cursor/community-plugins'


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

# ① 扫描器怎么找 plugin.json / mcp.json
for fn in ['packages/plugins/src/github.ts', 'packages/plugins/src/marketplace.ts',
           'packages/plugins/src/mcp-config.ts']:
    c, t = raw('%s/main/%s' % (R, fn), T)
    if c != 200:
        continue
    print('=' * 22, fn)
    for i, l in enumerate(t.split('\n')):
        ll = l.lower()
        if any(k in ll for k in ('.cursor-plugin', 'plugin.json', 'mcp.json', 'mcpServers',
                                 'manifest', 'readme', 'frontmatter', 'name:', 'version:')):
            print('  %4d: %s' % (i + 1, l.strip()[:170]))
    print()

# ② 既有「请求收录」的 issue 范式
c, iss = api('/repos/%s/issues?state=all&per_page=40&sort=created&direction=desc' % R, T)
items = iss if isinstance(iss, list) else []
cand = [i for i in items if 'mcp' in (i.get('title') or '').lower()
        and 'remove' not in (i.get('title') or '').lower()][:4]
for i in cand:
    print('#' * 22, '#%s %s' % (i.get('number'), i.get('title')))
    c, full = api('/repos/%s/issues/%s' % (R, i.get('number')), T)
    print((full.get('body') or '')[:1500])
    print()

# ③ 有没有 issue 模板
c, t = raw('%s/main/.github/ISSUE_TEMPLATE' % R, T)
print('ISSUE_TEMPLATE dir raw:', c)
