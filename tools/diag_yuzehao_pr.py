# -*- coding: utf-8 -*-
"""诊断 PR 422：查上游默认分支、fork 的 parent 关系、错误响应体。"""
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
UPSTREAM = 'YuzeHao2023/Awesome-MCP-Servers'
FORK = 'feng20100326/Awesome-MCP-Servers-1'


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
    for i in range(4):
        for op in OPENERS:
            try:
                r = op.open(u.Request('https://api.github.com' + path, data=body,
                                      headers=h, method=method), timeout=45)
                return json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                return {'HTTP': e.code, 'body': e.read().decode('utf-8', 'ignore')[:500]}
            except Exception:
                pass
        time.sleep(2)
    return {'ERR': 'network'}


def main():
    tok = gh_token()
    up = api('/repos/' + UPSTREAM, tok)
    print('上游:', up.get('full_name'), '| default_branch:', up.get('default_branch'),
          '| fork:', up.get('fork'))
    fk = api('/repos/' + FORK, tok)
    print('fork:', fk.get('full_name'), '| default:', fk.get('default_branch'))
    print('  parent:', (fk.get('parent') or {}).get('full_name'))
    print('  source:', (fk.get('source') or {}).get('full_name'))
    print('  html_url:', fk.get('html_url'))

    print('\n=== fork 的分支 ===')
    for b in (api('/repos/%s/branches?per_page=20' % FORK, tok) or []):
        print('  ', b.get('name'), (b.get('commit') or {}).get('sha', '')[:10])

    print('\n=== 已有的 PR（head=我们）===')
    prs = api('/repos/%s/pulls?state=all&head=feng20100326%%3Aadd%%2Fobscure-knowledge-mcp' % UPSTREAM, tok)
    if isinstance(prs, list):
        for x in prs:
            print('  #%s %s %s' % (x['number'], x['state'], x['html_url']))
    else:
        print('  ', prs)

    print('\n=== 试建 PR（读错误体）===')
    res = api('/repos/%s/pulls' % UPSTREAM, tok, 'POST', {
        'title': 'Add 偏门知识志 (Obscure Knowledge) MCP server',
        'head': '%s:add/obscure-knowledge-mcp' % FORK,
        'base': up.get('default_branch') or 'main',
        'body': 'Add 偏门知识志 (Obscure Knowledge) — Chinese-language obscure knowledge base '
                'with 8,349+ cited entries across 583 categories, plus an MCP server '
                '(search_knowledge / get_entry / list_categories). Repository: '
                'https://github.com/feng20100326/obscure-knowledge',
    })
    print('  ', res.get('html_url') or res)


if __name__ == '__main__':
    main()
