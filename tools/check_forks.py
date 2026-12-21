# -*- coding: utf-8 -*-
"""检查我们的各个 fork 状态（能否 push），并准备新 fork 名。"""
import json
import ssl
import subprocess
import urllib.request as u
import urllib.error

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, method='GET', data=None):
    body = json.dumps(data).encode() if data is not None else None
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://api.github.com' + path, data=body,
                                 headers=h, method=method), timeout=60)
            return r.getcode(), json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, {}


def main():
    tok = gh_token()
    print('########## A. 现有 fork 列表 ##########')
    c, forks = api('/repos/feng20100326/repos?per_page=100&type=owner', tok)
    if isinstance(forks, list):
        for f in forks:
            name = f['name']
            if 'awesome' in name.lower() or 'llms' in name.lower() or 'mcp' in name.lower():
                print('  %-45s fork=%s archived=%s pushed=%s' % (
                    name, f.get('fork'), f.get('archived'), f.get('pushed_at')))
    else:
        print('  ', str(forks)[:200])

    print()
    print('########## B. 目标 fork 的 push 权限与状态 ##########')
    for name in ('awesome-mcp-servers', 'Awesome-MCP-Servers-1'):
        c, d = api('/repos/feng20100326/%s' % name, tok)
        if c == 200:
            print('  %-28s exists  default_branch=%s  archived=%s  private=%s' % (
                name, d.get('default_branch'), d.get('archived'), d.get('private')))
            c2, d2 = api('/repos/feng20100326/%s/branches' % name, tok)
            if isinstance(d2, list):
                print('      branches:', [b['name'] for b in d2][:10])
        else:
            print('  %-28s HTTP %s' % (name, c))


if __name__ == '__main__':
    main()
