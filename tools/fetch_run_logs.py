# -*- coding: utf-8 -*-
"""拉取失败运行的日志（定位 publish 失败原因）。"""
import json
import ssl
import subprocess
import urllib.request as u
import zipfile
import io

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
REPO = 'feng20100326/obscure-knowledge'
RUN = '50741201681'


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def get(url, tok, accept='application/vnd.github+json'):
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh', 'Accept': accept}
    full = url if url.startswith('http') else 'https://api.github.com' + url
    for o in OPENERS:
        try:
            r = o.open(u.Request(full, headers=h), timeout=90)
            return r.getcode(), r.read()
        except Exception as e:
            err = str(e)
    return None, str(err).encode()


def main():
    tok = gh_token()
    c, body = get('/repos/%s/actions/runs/%s/logs' % (REPO, RUN), tok,
                  'application/vnd.github.v3+json')
    print('logs HTTP', c)
    if c == 200:
        try:
            z = zipfile.ZipFile(io.BytesIO(body))
            for name in z.namelist():
                txt = z.read(name).decode('utf-8', 'ignore')
                lines = txt.split('\n')
                keep = []
                for i, line in enumerate(lines, 1):
                    ll = line.lower()
                    if any(k in ll for k in ('error', 'fail', 'invalid', 'must ', 'publish', 'registry',
                                             'warn', 'denied', '403', '401', 'not found')):
                        keep.append('%4d: %s' % (i, line.rstrip()[:220]))
                if keep:
                    print('=== %s ===' % name)
                    print('\n'.join(keep[:80]))
        except Exception as e:
            print('zip err', e, body[:300])
    else:
        print(body[:600])


if __name__ == '__main__':
    main()
