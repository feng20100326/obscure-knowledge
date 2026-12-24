# -*- coding: utf-8 -*-
"""探测 Glama 的端点是真实 API 还是 SPA 兜底页，并查 sitemap 里有没有我们。"""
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


def call(url, method='GET', data=None, headers=None):
    h = {'User-Agent': UA, 'Accept': 'application/json,text/html,*/*'}
    if headers:
        h.update(headers)
    body = json.dumps(data).encode() if data is not None else None
    if data is not None:
        h['Content-Type'] = 'application/json'
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, data=body, headers=h, method=method), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def is_spa_fallback(body):
    return '<!DOCTYPE html>' in body[:200] or '<!doctype html>' in body[:200]


def main():
    print('########## A. 哪些端点是真实 API ##########')
    for url in ('https://glama.ai/api/mcp/servers',
                'https://glama.ai/api/mcp/servers/submit',
                'https://glama.ai/api/mcp/import',
                'https://glama.ai/api/mcp/claim',
                'https://glama.ai/api/mcp/scan',
                'https://glama.ai/api/mcp/servers.json'):
        c, b = call(url)
        spa = is_spa_fallback(b or '')
        ct = 'JSON' if b and b.strip().startswith(('{', '[')) else ('HTML/SPA' if spa else '?')
        print('  %-42s %s  %-9s len=%s' % (url[8:], c, ct, len(b) if b else 0))
        if ct == 'JSON':
            print('       ', (b or '')[:220])

    print()
    print('########## B. GET /v1/servers（文档提到的目录 API）##########')
    for url in ('https://glama.ai/v1/servers?search=obscure',
                'https://glama.ai/v1/servers/feng20100326/obscure-knowledge',
                'https://glama.ai/v1/servers?limit=2'):
        c, b = call(url)
        print('  %-52s -> %s len=%s' % (url[8:], c, len(b) if b else 0))
        if b and b.strip().startswith(('{', '[')):
            print('       ', b[:300])

    print()
    print('########## C. sitemap 里有没有我们 ##########')
    c, b = call('https://glama.ai/sitemap.xml')
    if b:
        print('  sitemap len=', len(b))
        hits = [m for m in re.findall(r'<loc>([^<]+)</loc>', b) if 'obscure' in m.lower()
                or 'feng20100326' in m.lower()]
        print('  含我们关键词的 url:', hits[:10] if hits else '无')
        print('  sitemap 总 url 数:', len(re.findall(r'<loc>', b)))
        print('  前 6 条:')
        for l in re.findall(r'<loc>([^<]+)</loc>', b)[:6]:
            print('    ', l[:100])


if __name__ == '__main__':
    main()
