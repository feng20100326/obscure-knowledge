# -*- coding: utf-8 -*-
"""验证官方 MCP Registry 是否已收录我们的服务器。"""
import json
import ssl
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]


def get(url):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': 'dsh',
                                               'Accept': 'application/json'}), timeout=45)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except Exception as e:
            err = str(e)
    return None, err


def main():
    name = 'io.github.feng20100326%2Fobscure-knowledge'
    urls = [
        'https://registry.modelcontextprotocol.io/v0.1/servers?search=obscure&limit=10',
        'https://registry.modelcontextprotocol.io/v0.1/servers/%s/versions' % name,
        'https://registry.modelcontextprotocol.io/v0.1/servers/%s/versions/latest' % name,
        'https://registry.modelcontextprotocol.io/v0/servers?search=obscure&limit=10',
    ]
    for url in urls:
        c, b = get(url)
        print('=' * 70)
        print(url)
        print('HTTP', c)
        if b:
            try:
                j = json.loads(b)
                print(json.dumps(j, ensure_ascii=False, indent=2)[:2500])
            except Exception:
                print(b[:800])
        print()


if __name__ == '__main__':
    main()
