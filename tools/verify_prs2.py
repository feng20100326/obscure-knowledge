# -*- coding: utf-8 -*-
"""楠岃瘉 TensorBlock PR #12422 鐨?diff 鍐呭涓庣姸鎬侊紝骞跺鏌ユ墍鏈?PR銆?""
import json
import ssl
import subprocess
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
    import time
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
    print('########## A. TensorBlock PR #12422 ##########')
    pr = api('/repos/TensorBlock/awesome-mcp-servers/pulls/12422', tok)
    print('  state=%s merged=%s mergeable_state=%s' % (
        pr.get('state'), pr.get('merged'), pr.get('mergeable_state')))
    print('  url:', pr.get('html_url'))
    print('  head:', (pr.get('head') or {}).get('label'), '| base:', (pr.get('base') or {}).get('ref'))
    print('  changed_files=%s +%s/-%s' % (
        pr.get('changed_files'), pr.get('additions'), pr.get('deletions')))
    print('  title:', pr.get('title'))
    files = api('/repos/TensorBlock/awesome-mcp-servers/pulls/12422/files', tok)
    if isinstance(files, list):
        for f in files:
            print('  FILE:', f.get('filename'))
            print('  PATCH:', (f.get('patch') or '')[:900])

    print()
    print('########## B. 鍏ㄩ儴 PR 鐘舵€?##########')
    # 銆?2-27 鏂板銆慴est-of-mcp-servers PR #1407锛?47 stars锛?026-12-26 鎻愬嚭锛?    for repo, num in (('punkpeye/awesome-mcp-servers', 24064),
                      ('TensorBlock/awesome-mcp-servers', 12422),
                      ('tolkonepiu/best-of-mcp-servers', 1407),
                      ('thedaviddias/llms-txt-hub', 3996),
                      ('YuzeHao2023/Awesome-MCP-Servers', 1506)):
        p = api('/repos/%s/pulls/%d' % (repo, num), tok)
        print('  %-44s #%-6s %-6s merged=%-6s %s' % (
            repo, num, p.get('state'), p.get('merged'), p.get('mergeable_state')))


if __name__ == '__main__':
    main()

