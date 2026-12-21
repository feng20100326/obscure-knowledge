# -*- coding: utf-8 -*-
"""查 Glama 是否已自动收录我们的 MCP server，并看 punkpeye 的 backlink 要求。"""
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


def get(url, hdrs=None):
    h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                       '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
         'Accept': 'text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8'}
    if hdrs:
        h.update(hdrs)
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers=h), timeout=45)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception as e:
            err = str(e)
    return None, err


def main():
    print('########## A. Glama 搜索我们的 server ##########')
    for url in ('https://glama.ai/mcp/servers/io.github.feng20100326%2Fobscure-knowledge',
                'https://glama.ai/mcp/servers?query=obscure-knowledge',
                'https://glama.ai/api/mcp/servers?search=obscure',
                'https://glama.ai/mcp/servers'):
        c, b = get(url)
        print('---', url, '->', c, 'len=', len(b) if b else 0)
        if c == 200 and b:
            hit = 'obscure-knowledge' in b.lower() or 'feng20100326' in b.lower()
            print('   contains ours:', hit)
            if hit:
                i = b.lower().find('obscure')
                print('   snippet:', b[max(0, i - 300): i + 500].replace('\n', ' ')[:700])
        print()

    print('########## B. punkpeye CONTRIBUTING（backlink 要求）##########')
    for url in ('https://raw.githubusercontent.com/punkpeye/awesome-mcp-servers/main/CONTRIBUTING.md',
                'https://raw.githubusercontent.com/punkpeye/awesome-mcp-servers/main/README.md'):
        c, b = get(url)
        print('---', url, '->', c, 'len=', len(b) if b else 0)
        if c == 200 and b:
            low = b.lower()
            for kw in ('glama', 'backlink', 'add to glama', 'prerequisite'):
                i = low.find(kw)
                if i >= 0:
                    print('   [%s] ...%s...' % (kw, b[max(0, i - 350): i + 450].replace('\n', ' ')))
                    print()
                    break
        print()


if __name__ == '__main__':
    main()
