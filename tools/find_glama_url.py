# -*- coding: utf-8 -*-
"""找出 Glama 上我们 server 的真实规范 URL、徽章 URL、分类与图标。"""
import io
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
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')


def get(url):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA,
                                               'Accept': 'text/html,*/*'}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception as e:
            err = str(e)
    return None, err


def main():
    print('########## A. 候选 URL 的 title / canonical ##########')
    cands = [
        'https://glama.ai/mcp/servers/feng20100326/obscure-knowledge',
        'https://glama.ai/mcp/servers/io.github.feng20100326/obscure-knowledge',
        'https://glama.ai/mcp/servers/io.github.feng20100326%2Fobscure-knowledge',
    ]
    for url in cands:
        c, b = get(url)
        title = ''
        m = re.search(r'<title>(.*?)</title>', b or '', re.S)
        if m:
            title = m.group(1)[:110]
        canon = ''
        m2 = re.search(r'<link[^>]+rel="canonical"[^>]+href="([^"]+)"', b or '')
        if m2:
            canon = m2.group(1)
        print('  %-70s -> %s' % (url[:70], c))
        print('      title: %s' % title)
        print('      canonical: %s' % canon)

    print()
    print('########## B. 搜索结果页里我们条目的 href ##########')
    c, b = get('https://glama.ai/mcp/servers?query=obscure-knowledge')
    if b:
        hrefs = set(re.findall(r'href="(/mcp/servers/[^"]*obscure[^"]*)"', b))
        print('  found hrefs:')
        for h in sorted(hrefs):
            print('   ', h)
        # 找显示的条目块
        for m in re.finditer(r'<a[^>]+href="(/mcp/servers/[^"]*obscure[^"]*)"[^>]*>(.*?)</a>',
                             b, re.S):
            txt = re.sub(r'<[^>]+>', '', m.group(2)).strip()[:90]
            print('    link:', m.group(1), '| text:', txt)

    print()
    print('########## C. Glama 徽章 URL 可达性 ##########')
    for u_ in ('https://glama.ai/mcp/servers/feng20100326/obscure-knowledge/badges/score.svg',
               'https://glama.ai/mcp/servers/io.github.feng20100326/obscure-knowledge/badges/score.svg'):
        c, b = get(u_)
        print('  %-85s -> %s  %s' % (u_[8:], c, (b[:80] if b else '')))


if __name__ == '__main__':
    main()
