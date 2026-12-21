# -*- coding: utf-8 -*-
"""查 Glama 的 /v1/servers 目录 API（可能无需注册即可拉取），以及我们的收录状态。"""
import json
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


def get(url):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA,
                                               'Accept': 'application/json,text/html,*/*'}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception as e:
            err = str(e)
    return None, err


def main():
    print('########## A. /v1/servers 目录 API ##########')
    for url in ('https://glama.ai/v1/servers?search=obscure-knowledge&limit=5',
                'https://glama.ai/v1/servers?query=obscure-knowledge&limit=5',
                'https://glama.ai/v1/servers/io.github.feng20100326%2Fobscure-knowledge'):
        c, b = get(url)
        print('---', url, '->', c, 'len=', len(b) if b else 0)
        if b:
            print('   ', (b or '')[:500].replace('\n', ' '))
        print()

    print('########## B. Glama 页面里的 API 文档说明 ##########')
    c, b = get('https://glama.ai/mcp/reference')
    if b:
        import re
        low = b.lower()
        for kw in ('/v1/servers', 'api key', 'api_key', 'authorization', 'bearer'):
            i = low.find(kw)
            if i > 0:
                txt = re.sub(r'<[^>]+>', ' ', b[max(0, i - 400): i + 600])
                print('  [%s] %s' % (kw, re.sub(r'\s+', ' ', txt).strip()[:520]))
                print()
                break

    print('########## C. 我们是否已被 Glama 收录（独立页再确认）##########')
    for url in ('https://glama.ai/mcp/servers/io.github.feng20100326%2Fobscure-knowledge',
                'https://glama.ai/mcp/servers/feng20100326/obscure-knowledge'):
        c, b = get(url)
        t = ''
        if b:
            import re
            m = re.search(r'<title>(.*?)</title>', b, re.S)
            t = m.group(1)[:100] if m else ''
        print('  %-72s %s | %s' % (url[8:], c, t))


if __name__ == '__main__':
    main()
