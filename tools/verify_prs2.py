# -*- coding: utf-8 -*-
"""Check the state of all external-directory PRs/entries for obscure-knowledge."""
import json
import ssl
import subprocess
import time
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'

PRS = [
    ('punkpeye/awesome-mcp-servers', 24064),
    ('TensorBlock/awesome-mcp-servers', 12422),
    ('tolkonepiu/best-of-mcp-servers', 1407),
    ('thedaviddias/llms-txt-hub', 3996),
    ('YuzeHao2023/Awesome-MCP-Servers', 1506),
]


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, tries=4):
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    for i in range(tries):
        for o in OPENERS:
            try:
                r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=120)
                return json.loads(r.read().decode())
            except Exception:
                pass
        time.sleep(3 + i * 3)
    return {}


def main():
    tok = gh_token()

    print('########## A. PR status ##########')
    for repo, num in PRS:
        p = api('/repos/%s/pulls/%d' % (repo, num), tok)
        print('  %-44s #%-6s state=%-8s merged=%-6s mergeable=%-10s updated=%s' % (
            repo, num, p.get('state'), p.get('merged'), p.get('mergeable_state'),
            p.get('updated_at')))
        if p.get('merged'):
            print('      merged_at=%s url=%s' % (p.get('merged_at'), p.get('html_url')))
        elif p.get('state') == 'closed':
            print('      closed_at=%s url=%s' % (p.get('closed_at'), p.get('html_url')))

    print()
    print('########## B. mcpHQ issue #2344 (bot pickup) ##########')
    iss = api('/repos/mcpHQ/awesome-mcp-servers/issues/2344', tok)
    print('  state=%s comments=%s updated=%s' % (
        iss.get('state'), iss.get('comments'), iss.get('updated_at')))
    print('  title:', iss.get('title'))

    # any PR in mcpHQ that mentions obscure-knowledge
    found = api('/search/issues?q=repo:mcpHQ/awesome-mcp-servers+obscure-knowledge+in:title,body+type:pr', tok)
    items = (found.get('items') or [])
    if items:
        for it in items:
            print('  PR HIT:', it.get('number'), it.get('state'), it.get('html_url'),
                  '| updated', it.get('updated_at'))
    else:
        print('  no PR in mcpHQ referencing obscure-knowledge yet')

    # latest comments on the issue (bot replies)
    cmts = api('/repos/mcpHQ/awesome-mcp-servers/issues/2344/comments', tok)
    if isinstance(cmts, list):
        for c in cmts[-6:]:
            body = (c.get('body') or '').replace('\r', ' ')
            body = ' '.join(body.split())[:300]
            print('  COMMENT by %s @ %s: %s' % (
                (c.get('user') or {}).get('login'), c.get('updated_at'), body))

    print()
    print('########## C. fork branches prepared by the bot ##########')
    branches = api('/repos/feng20100326/awesome-mcp-servers/branches?per_page=100', tok)
    if isinstance(branches, list):
        names = [b.get('name') for b in branches
                 if 'obscure' in (b.get('name') or '').lower()]
        print('  matching branches:', names if names else '(none)')
    else:
        print('  (fork branch listing unavailable)')


if __name__ == '__main__':
    main()
