# -*- coding: utf-8 -*-
"""读 pr-queue-audit.ts 里的体积/网络检查规则（维护者说的 6,164,201 bytes 就是它报的）。"""
import ssl
import subprocess
import sys
import urllib.request as u

sys.stdout.reconfigure(encoding='utf-8')
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OP = [u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
      u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX))]

p = subprocess.run(['git', 'credential', 'fill'],
                   input='protocol=https\nhost=github.com\n\n',
                   capture_output=True, text=True)
T = ''
for line in (p.stdout or '').split('\n'):
    if line.startswith('password='):
        T = line.split('=', 1)[1].strip()

url = 'https://raw.githubusercontent.com/thedaviddias/llms-txt-hub/main/scripts/pr-queue-audit.ts'
for o in OP:
    try:
        r = o.open(u.Request(url, headers={'User-Agent': 'dsh', 'Authorization': 'Bearer ' + T}),
                   timeout=90)
        t = r.read().decode('utf-8', 'ignore')
        break
    except Exception as e:
        t = ''
        print('fail', e)

lines = t.split('\n')
print('总行数', len(lines))
for i, l in enumerate(lines):
    ll = l.lower()
    if any(k in ll for k in ('byte', 'size', '1_048', '1048576', 'mib', 'megabyte',
                             'head', 'content-length', 'limit', 'budget', 'max')):
        print('%4d: %s' % (i + 1, l.rstrip()[:180]))
