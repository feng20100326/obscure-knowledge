# -*- coding: utf-8 -*-
"""查 llms-txt-hub PR #3429 被关闭的原因 + 确认 best-of 目录是否真的收录了我们。"""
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

print('===== llms-txt-hub PR #3429 =====')
c, pr = api('/repos/thedaviddias/llms-txt-hub/pulls/3429', T)
print('state=%s merged=%s merged_at=%s closed_at=%s mergeable_state=%s' %
      (pr.get('state'), pr.get('merged'), pr.get('merged_at'), pr.get('closed_at'),
       pr.get('mergeable_state')))
print('title:', pr.get('title'))
print('url:', pr.get('html_url'))
c, cs = api('/repos/thedaviddias/llms-txt-hub/issues/3429/comments', T)
print('\n评论 %d 条：' % len(cs if isinstance(cs, list) else []))
for x in (cs if isinstance(cs, list) else [])[-6:]:
    print('  [%s] %s: %s' % (str(x.get('created_at'))[:16], (x.get('user') or {}).get('login'),
                              (x.get('body') or '')[:400].replace('\n', ' ')))
c, ev = api('/repos/thedaviddias/llms-txt-hub/issues/3429/events', T)
for e in (ev if isinstance(ev, list) else [])[-6:]:
    print('  event: %s by %s' % (e.get('event'), (e.get('actor') or {}).get('login')))

print('\n===== best-of 目录是否收录我们 =====')
for br in ('main', 'master'):
    c, rd = raw('tolkonepiu/best-of-mcp-servers/%s/README.md' % br, T)
    if c == 200:
        hits = [l for l in rd.split('\n') if 'obscure-knowledge' in l.lower()]
        print('README 分支=%s len=%d 命中=%d' % (br, len(rd), len(hits)))
        for h in hits[:3]:
            print('   ', h.strip()[:200])
        break
c, py = raw('tolkonepiu/best-of-mcp-servers/main/projects.yaml', T)
if c == 200:
    print('projects.yaml 含我们:', 'feng20100326/obscure-knowledge' in py)
