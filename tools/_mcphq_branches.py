# -*- coding: utf-8 -*-
"""看 mcpHQ 机器人在我们 fork 上建的两个分支相对上游 main 的实际改动。"""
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
UP = 'mcpHQ/awesome-mcp-servers'
FORK = 'feng20100326/awesome-mcp-servers'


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
            r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=120)
            return r.getcode(), json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, {}
        except Exception:
            pass
    return None, {}


T = tok()
c, up = api('/repos/%s/git/ref/heads/main' % UP, T)
up_sha = (up.get('object') or {}).get('sha')
print('上游 main:', up_sha)

for br in ('add/obscure-knowledge-mcp-server', 'add/obscure-knowledge-mcp'):
    c, r = api('/repos/%s/git/ref/heads/%s' % (FORK, br), T)
    sha = (r.get('object') or {}).get('sha')
    if not sha:
        print('\n%s: 取不到 sha' % br)
        continue
    c, cmp = api('/repos/%s/compare/%s...%s' % (FORK, up_sha, sha), T)
    if not isinstance(cmp, dict):
        print('\n%s: compare 失败 %s' % (br, cmp))
        continue
    files = cmp.get('files') or []
    print('\n=== %s (%s) ===' % (br, sha[:8]))
    print('  提交数 %s，文件 %s' % (len(cmp.get('commits') or []), len(files)))
    for f in files[:8]:
        print('   %-46s +%s/-%s' % (str(f.get('filename'))[:46],
                                     f.get('additions'), f.get('deletions')))
    for f in files:
        if f.get('filename', '').endswith('servers.json'):
            patch = f.get('patch') or ''
            i = patch.find('+  {')
            print('\n  --- servers.json 新增片段 ---')
            print('\n'.join(patch.split('\n')[:24]))
