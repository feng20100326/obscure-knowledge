# -*- coding: utf-8 -*-
"""查 Glama 的收录机制：是否有手动提交入口 / 同步频率说明 / 官方 Registry 数据源。"""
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


def get(url):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception as e:
            err = str(e)
    return None, err


def main():
    print('########## A. Glama 文档：数据源与提交方式 ##########')
    for url in ('https://glama.ai/mcp',
                'https://glama.ai/mcp/servers',
                'https://docs.glama.ai/',
                'https://glama.ai/mcp/reference'):
        c, b = get(url)
        print('---', url, '->', c, 'len=', len(b) if b else 0)
        if b and c == 200:
            low = b.lower()
            for kw in ('official registry', 'modelcontextprotocol.io', 'add server', 'submit',
                       'daily', 'hourly', 'synced', 'import'):
                i = low.find(kw)
                if i > 0:
                    txt = re.sub(r'<[^>]+>', ' ', b[max(0, i - 260): i + 320])
                    print('    [%s] %s' % (kw, re.sub(r'\s+', ' ', txt).strip()[:300]))
                    print()
                    break
        print()

    print('########## B. Glama 的 Add Server 入口（是否仍需注册）##########')
    for url in ('https://glama.ai/mcp/servers/new', 'https://glama.ai/api/authentication/sign-up'):
        c, b = get(url)
        print('---', url, '->', c, 'len=', len(b) if b else 0)
        if c == 200 and b and len(b) < 6000:
            print(b[:900])


if __name__ == '__main__':
    main()
