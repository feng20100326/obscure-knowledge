# -*- coding: utf-8 -*-
"""查 Glama api/mcp/servers 与 mcp.so 的提交机制（是否可无认证提交）。"""
import json
import re
import ssl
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


def req(url, method='GET', data=None, headers=None):
    h = {'User-Agent': UA, 'Accept': 'application/json,text/html,*/*'}
    if headers:
        h.update(headers)
    body = json.dumps(data).encode() if data is not None else None
    if data is not None:
        h['Content-Type'] = 'application/json'
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, data=body, headers=h, method=method), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception as e:
            err = str(e)
    return None, err


def main():
    print('########## A. Glama api/mcp/servers 的返回与参数 ##########')
    c, b = req('https://glama.ai/api/mcp/servers?limit=2')
    print('  HTTP', c, 'len', len(b) if b else 0)
    if b:
        try:
            j = json.loads(b)
            print('  keys:', list(j.keys())[:10] if isinstance(j, dict) else type(j))
            if isinstance(j, dict) and j.get('data'):
                d0 = j['data'][0]
                print('  sample keys:', list(d0.keys())[:16])
                print('  sample name:', d0.get('name') or d0.get('fullName'))
        except Exception as e:
            print('  not json:', b[:300])

    print()
    print('  -- 试搜索参数 --')
    for q in ('?search=obscure-knowledge', '?query=obscure-knowledge', '?q=obscure-knowledge'):
        c, b = req('https://glama.ai/api/mcp/servers' + q)
        hit = 'obscure' in (b or '').lower()
        print('   %-32s -> %s len=%s 含obscure=%s' % (q, c, len(b) if b else 0, hit))

    print()
    print('########## B. mcp.so 提交机制 ##########')
    c, b = req('https://mcp.so/')
    if b:
        # 找 add/submit 链接
        links = set(re.findall(r'href="(/[a-z0-9/_-]*(?:add|submit|new|publish)[a-z0-9/_-]*)"', b, re.I))
        print('  提交相关链接:', sorted(links)[:12] if links else '（首页未发现）')
        for kw in ('Add Server', 'Submit', 'Publish', 'Sign in', 'Log in'):
            i = b.find(kw)
            if i > 0:
                print('  [%s] 出现在首页: %s' % (kw, re.sub(r'<[^>]+>', ' ', b[max(0, i - 120):i + 160]).strip()[:240]))
    c, b = req('https://mcp.so/search?q=obscure')
    print('  搜索页 ->', c, 'len', len(b) if b else 0)
    if b:
        hits = re.findall(r'href="(/[a-z0-9/_-]*obscure[a-z0-9/_-]*)"', b, re.I)
        print('  命中链接:', sorted(set(hits))[:8] if hits else '（无）')

    print()
    print('########## C. mcp.so 的 API 探测 ##########')
    for url in ('https://mcp.so/api/servers?search=obscure',
                'https://mcp.so/api/servers?q=obscure',
                'https://mcp.so/api/search?q=obscure',
                'https://mcp.so/api/servers/obscure-knowledge'):
        c, b = req(url)
        print('  %-48s -> %s len=%s' % (url[8:], c, len(b) if b else 0))


if __name__ == '__main__':
    main()
