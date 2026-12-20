# -*- coding: utf-8 -*-
"""查两笔目录 PR 的当前状态。"""
import json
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


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, method='GET', data=None, tok=None):
    body = json.dumps(data).encode() if data is not None else None
    h = {'Authorization': f'Bearer {tok}', 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    for i in range(4):
        for op in OPENERS:
            try:
                r = op.open(u.Request('https://api.github.com' + path, data=body,
                                      headers=h, method=method), timeout=45)
                return json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                return {'HTTP': e.code, 'body': e.read().decode('utf-8', 'ignore')[:200]}
            except Exception:
                pass
        time.sleep(2)
    return {'ERR': 'network'}


def main():
    tok = gh_token()
    print('=== llms-txt hub PR #3429 ===')
    pr = api('/repos/thedaviddias/llms-txt-hub/pulls/3429', tok=tok)
    print('  state=%s merged=%s mergeable=%s' % (pr.get('state'), pr.get('merged'),
                                                pr.get('mergeable_state')))
    print(' ', pr.get('html_url'))
    try:
        for c in api('/repos/thedaviddias/llms-txt-hub/commits/' + pr['head']['sha']
                     + '/check-runs', tok=tok)['check_runs']:
            print('   CI:', c['name'], c['status'], c.get('conclusion'))
    except Exception as e:
        print('   CI 查询失败', e)
    cms = api('/repos/thedaviddias/llms-txt-hub/issues/3429/comments', tok=tok)
    if isinstance(cms, list):
        for x in cms[-2:]:
            body = x['body'].replace('\n', ' ')[:180]
            print('   comment[%s]: %s' % (x['user']['login'], body))

    print('\n=== appcypher PR ===')
    prs = api('/repos/appcypher/awesome-mcp-servers/pulls?state=all'
              '&head=feng20100326%3Aadd%2Fobscure-knowledge-mcp', tok=tok)
    if isinstance(prs, list):
        if prs:
            for x in prs:
                print('  #%s %s %s' % (x['number'], x['state'], x['html_url']))
        else:
            print('  （无 PR）')
    else:
        print(' ', prs)
    br = api('/repos/feng20100326/awesome-mcp-servers/branches/add/obscure-knowledge-mcp', tok=tok)
    print('  fork 分支:', br.get('name') or br.get('ERR'),
          '| sha:', (br.get('commit') or {}).get('sha', '')[:10])


if __name__ == '__main__':
    main()
