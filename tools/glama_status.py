# -*- coding: utf-8 -*-
"""聚焦核查 Glama 是否已收录我们（独立页 / 徽章 / 搜索结果）。"""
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
SLUG = 'feng20100326/obscure-knowledge'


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
    print('=== 1. 独立页 ===')
    c, b = get('https://glama.ai/mcp/servers/' + SLUG)
    title = ''
    m = re.search(r'<title>(.*?)</title>', b or '', re.S)
    if m:
        title = m.group(1)[:110]
    listed = 'not listed on Glama' not in (b or '')
    print('  HTTP', c, '| title:', title)
    print('  收录状态:', '已收录' if (c == 200 and listed) else '未收录（404 或 not listed）')

    print()
    print('=== 2. 徽章 SVG ===')
    c, b = get('https://glama.ai/mcp/servers/' + SLUG + '/badges/score.svg')
    m = re.search(r'<title>(.*?)</title>', b or '', re.S)
    print('  HTTP', c, '|', m.group(1)[:120] if m else (b or '')[:80])

    print()
    print('=== 3. 搜索结果页是否列出我们 ===')
    c, b = get('https://glama.ai/mcp/servers?query=obscure-knowledge')
    if b:
        found = re.findall(r'href="(/mcp/servers/[^"]*obscure[^"]*)"', b)
        print('  href 命中:', sorted(set(found))[:6] if found else '（无）')
        cnt = re.search(r'([\d,]+)\s+servers', b)
        print('  页面声明结果数:', cnt.group(1) if cnt else '?')

    print()
    print('=== 4. Glama 目录页更新时间 ===')
    c, b = get('https://glama.ai/mcp/servers')
    m = re.search(r'([\d,]+)\s+servers\.\s*Updated\s*([0-9\-: ]+)', b or '')
    if m:
        print('  servers=%s  Updated=%s' % (m.group(1), m.group(2).strip()))
    else:
        print('  （未解析到）')


if __name__ == '__main__':
    main()
