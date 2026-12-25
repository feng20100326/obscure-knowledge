# -*- coding: utf-8 -*-
"""扫描「不要求 Glama backlink」的 MCP 列表，找可以立即提 PR 的目标。"""
import json
import re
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
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'

CANDIDATES = [
    'varunon9/awesome-mcp-servers',
    'mattshumer/awesome-llm',
    'Tsumugi/awesome-mcp-servers',
    'wong2/awesome-mcp-servers',
    'punkpeye/awesome-mcp-servers',
    'appcypher/awesome-mcp-servers',
    'TensorBlock/awesome-mcp-servers',
    'yamadashy/repomix-mcp',
]


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok):
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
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


def raw(path, tok):
    h = {'User-Agent': 'dsh', 'Authorization': 'Bearer ' + tok}
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://raw.githubusercontent.com/' + path, headers=h), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    print('%-42s %-8s %-7s %-9s %s' % ('repo', 'stars', 'PR可用', '要backlink', '备注'))
    for repo in CANDIDATES:
        c, d = api('/repos/%s' % repo, tok)
        if c != 200:
            print('%-42s HTTP %s' % (repo, c))
            continue
        stars = d.get('stargazers_count', 0)
        # pulls 端点可用性
        cp, dp = api('/repos/%s/pulls?state=open&per_page=1' % repo, tok)
        pr_ok = cp == 200
        # 是否强制 backlink
        cc, contrib = raw('%s/HEAD/CONTRIBUTING.md' % repo, tok)
        need_link = False
        note = ''
        if cc == 200 and contrib:
            low = contrib.lower()
            if 'glama.ai' in low:
                need_link = True
                note = 'CONTRIBUTING 要求 Glama backlink'
            elif 'backlink' in low:
                need_link = True
                note = 'CONTRIBUTING 提到 backlink'
            else:
                note = 'CONTRIBUTING 未提 backlink'
        else:
            note = '无 CONTRIBUTING'
        print('%-42s %-8s %-7s %-9s %s' % (repo, stars, '是' if pr_ok else '否',
                                             '是' if need_link else '否', note))


if __name__ == '__main__':
    main()
