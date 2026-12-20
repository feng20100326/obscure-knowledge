# -*- coding: utf-8 -*-
"""探测多个 awesome-mcp-servers 列表：PR 端点是否可用 + 是否强制 Glama backlink。
目标：找一个「允许从 fork 提 PR 且不强制 Glama backlink」的列表。
"""
import json
import re
import ssl
import subprocess
import time
import urllib.error
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler({'http': 'http://127.0.0.1:7897',
                                   'https': 'http://127.0.0.1:7897'}),
                   u.HTTPSHandler(context=CTX)),
]
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36'}

CANDIDATES = [
    'appcypher/awesome-mcp-servers',
    'punkpeye/awesome-mcp-servers',
    'wong2/awesome-mcp-servers',
    'TensorBlock/awesome-mcp-servers',
    'YuzeHao2023/Awesome-MCP-Servers',
    'James-LG/awesome-mcp-servers',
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
    h = {'Authorization': f'Bearer {tok}', 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    for i in range(3):
        for op in OPENERS:
            try:
                r = op.open(u.Request('https://api.github.com' + path, data=body,
                                      headers=h, method=method), timeout=45)
                return json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                return {'HTTP': e.code}
            except Exception:
                pass
        time.sleep(2)
    return {'ERR': 'network'}


def raw(url):
    for op in OPENERS:
        try:
            r = op.open(u.Request(url, headers=UA), timeout=45)
            return r.status, r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return 0, ''


def main():
    tok = gh_token()
    print('%-42s %-9s %-7s %-9s %s' % ('仓库', 'stars', 'PR端点', '要Glama', '说明'))
    print('-' * 104)
    for repo in CANDIDATES:
        info = api('/repos/' + repo, tok)
        stars = info.get('stargazers_count', '?')
        # PR 端点可用性
        prs = api('/repos/' + repo + '/pulls?state=open&per_page=1', tok)
        pr_ok = '可用' if isinstance(prs, list) else ('HTTP%s' % prs.get('HTTP', 'ERR'))
        # 是否强制 Glama backlink
        need = '?'
        note = ''
        for f in ('CONTRIBUTING.md', '.github/CONTRIBUTING.md'):
            c, b = raw('https://raw.githubusercontent.com/%s/main/%s' % (repo, f))
            if c != 200:
                c, b = raw('https://raw.githubusercontent.com/%s/master/%s' % (repo, f))
            if c == 200:
                low = b.lower()
                need = '是' if 'glama' in low and 'backlink' in low else ('提到glama' if 'glama' in low else '否')
                m = re.search(r'^#+\s*(.+)$', b, re.M)
                note = (m.group(1).strip()[:40] if m else '') + f' / {len(b)}B'
                break
        else:
            need = '无CONTRIB'
        print('%-42s %-9s %-7s %-9s %s' % (repo, stars, pr_ok, need, note))
        time.sleep(0.5)


if __name__ == '__main__':
    main()
