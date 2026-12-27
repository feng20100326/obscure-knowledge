# -*- coding: utf-8 -*-
"""读 llms-txt-hub 的校验脚本：validate-websites.ts / check-frontmatter.ts / check-mdx-length.ts"""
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
for fn in ['scripts/validate-websites.ts', 'scripts/check-frontmatter.ts',
           'scripts/check-mdx-length.ts']:
    c, body = raw('%s/main/%s' % (R, fn), T)
    print('#' * 24, fn, 'HTTP', c, 'len', len(body or ''))
    txt = body or ''
    # 只打印与尺寸/字段/分类相关的行，避免刷屏
    keep = []
    for i, l in enumerate(txt.split('\n')):
        ll = l.lower()
        if any(k in ll for k in ('size', 'byte', 'limit', '1024', 'mi', 'categor',
                                 'required', 'llmsurl', 'llmsfullurl', 'max', 'frontmatter',
                                 'schema', 'zod', '1_048', '1048576')):
            keep.append('%4d: %s' % (i + 1, l.rstrip()[:170]))
    print('\n'.join(keep[:70]) if keep else txt[:1500])
    print()
