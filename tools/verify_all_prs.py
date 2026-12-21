# -*- coding: utf-8 -*-
"""验证 punkpeye PR #24064：diff 内容、状态、CI。同时复查另外两笔 PR。"""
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


def api(path, tok):
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=90)
            return json.loads(r.read().decode())
        except Exception:
            pass
    return {}


def main():
    tok = gh_token()
    print('########## A. punkpeye PR #24064 ##########')
    pr = api('/repos/punkpeye/awesome-mcp-servers/pulls/24064', tok)
    print('  state=%s merged=%s mergeable=%s mergeable_state=%s' % (
        pr.get('state'), pr.get('merged'), pr.get('mergeable'), pr.get('mergeable_state')))
    print('  url:', pr.get('html_url'))
    print('  head:', pr.get('head', {}).get('label'), '| base:', pr.get('base', {}).get('ref'))
    print('  changed_files:', pr.get('changed_files'), '| additions:', pr.get('additions'),
          '| deletions:', pr.get('deletions'))
    print('  title:', pr.get('title'))
    # diff
    d = api('/repos/punkpeye/awesome-mcp-servers/pulls/24064/files', tok)
    if isinstance(d, list) and d:
        for f in d:
            print('  FILE:', f.get('filename'), '+%s/-%s' % (f.get('additions'), f.get('deletions')))
            print('  PATCH:', (f.get('patch') or '')[:900])

    print()
    print('########## B. 另外两笔 PR 状态 ##########')
    for repo, num in (('thedaviddias/llms-txt-hub', 3429),
                      ('YuzeHao2023/Awesome-MCP-Servers', 1506)):
        p = api('/repos/%s/pulls/%d' % (repo, num), tok)
        print('  %s#%d state=%s merged=%s mergeable_state=%s' % (
            repo, num, p.get('state'), p.get('merged'), p.get('mergeable_state')))


if __name__ == '__main__':
    main()
