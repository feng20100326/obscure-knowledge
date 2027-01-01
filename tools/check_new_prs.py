# -*- coding: utf-8 -*-
"""核对 12-31/01-01 新提交的两笔：composio PR #1140、cursor issue #651，以及 ccplugins 被拒详情。"""
import json
import ssl
import subprocess
import sys
import urllib.request as u

sys.stdout.reconfigure(encoding='utf-8')
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OP = [u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
      u.build_opener(u.ProxyHandler({'http': 'http://127.0.0.1:7897',
                                     'https': 'http://127.0.0.1:7897'}),
                     u.HTTPSHandler(context=CTX))]
p = subprocess.run(['git', 'credential', 'fill'],
                   input='protocol=https\nhost=github.com\n\n',
                   capture_output=True, text=True)
TOK = [l.split('=', 1)[1].strip() for l in (p.stdout or '').split('\n')
       if l.startswith('password=')][0]


def api(path):
    h = {'Authorization': 'Bearer ' + TOK, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    for o in OP:
        try:
            r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=60)
            return json.loads(r.read().decode())
        except Exception:
            pass
    return {}


def show_comments(repo, num, kind='issues'):
    cs = api('/repos/%s/%s/%s/comments?per_page=30' % (repo, kind, num))
    for c in (cs if isinstance(cs, list) else []):
        body = (c.get('body') or '').replace('\r', ' ').replace('\n', ' ')
        print('      💬 %s @%s: %s' % (str(c.get('created_at'))[:16],
                                      c.get('user', {}).get('login'), body[:260]))


print('=== composio-community/awesome-claude-plugins PR #1140 ===')
d = api('/repos/composio-community/awesome-claude-plugins/pulls/1140')
print('  state=%s merged=%s draft=%s mergeable=%s updated=%s' % (
    d.get('state'), d.get('merged'), d.get('draft'), d.get('mergeable'),
    str(d.get('updated_at'))[:19]))
print('  title=%s' % d.get('title'))
show_comments('composio-community/awesome-claude-plugins', 1140, 'issues')
show_comments('composio-community/awesome-claude-plugins', 1140, 'pulls')

print('\n=== cursor/community-plugins issue #651 ===')
i = api('/repos/cursor/community-plugins/issues/651')
if i:
    print('  state=%s title=%s created=%s updated=%s' % (
        i.get('state'), i.get('title'), str(i.get('created_at'))[:19],
        str(i.get('updated_at'))[:19]))
    show_comments('cursor/community-plugins', 651, 'issues')
else:
    print('  查不到（仓库名可能不同）')
    for name in ('cursor/community-plugins', 'grok-build/community-plugins',
                 'grok-build/directory'):
        r = api('/repos/' + name)
        print('   %-34s -> %s' % (name, r.get('full_name') or r.get('message')))
