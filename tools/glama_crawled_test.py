# -*- coding: utf-8 -*-
"""两个决定性检验：
A) Glama 的工具 sitemap 里有没有我们的工具名 → 判断 Glama 到底有没有爬过我们仓库
B) 找「文件数很大」的样本对照，看是否存在收录阈值
"""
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
OUR_TOOLS = ['search_knowledge', 'get_entry', 'list_categories']


def get(url):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA}), timeout=120)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    print('########## A. Glama 工具 sitemap 里有没有我们的工具 ##########')
    found_any = False
    for i in range(1, 9):
        c, b = get('https://glama.ai/sitemaps/mcp-tools/%d.xml' % i)
        if c != 200:
            print('  shard %d -> %s' % (i, c))
            continue
        urls = re.findall(r'<loc>([^<]+)</loc>', b or '')
        hits = [x for x in urls if any('/%s' % t in x.lower() for t in OUR_TOOLS)]
        print('  shard %d: %d 条 url，命中我们工具: %s' % (i, len(urls), hits[:4] if hits else '无'))
        if hits:
            found_any = True
    if not found_any:
        print('  → Glama 从未抓到过我们的工具（说明根本没爬到或没解析出工具）')

    print()
    print('########## B. Glama 站内搜我们的工具名 ##########')
    for q in ('search_knowledge', 'obscure-knowledge', 'obscur'):
        c, b = get('https://glama.ai/mcp/servers?query=' + q)
        if c == 200 and b:
            hits = sorted(set(re.findall(r'href="(/mcp/servers/[^"]*obscure[^"]*)"', b, re.I)))
            print('  query=%-18s 命中: %s' % (q, hits[:4] if hits else '无'))

    print()
    print('########## C. Glama 的 tool sitemap 索引里有没有我们的 repo 形态 ##########')
    c, b = get('https://glama.ai/sitemaps/mcp-tools/1.xml')
    if c == 200:
        urls = re.findall(r'<loc>([^<]+)</loc>', b or '')
        print('  样例:')
        for x in urls[:6]:
            print('   ', x[:120])


if __name__ == '__main__':
    main()
