# -*- coding: utf-8 -*-
"""扫 Glama 全部 mcp-servers sitemap 分片，确认我们是否被收录（页面未生成但已入索引）。"""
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
            r = o.open(u.Request(url, headers={'User-Agent': UA}), timeout=120)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    total = 0
    ours = []
    samples = []
    for i in range(1, 18):
        url = 'https://glama.ai/sitemaps/mcp-servers/%d.xml' % i
        c, b = get(url)
        if c != 200:
            print('  shard %d -> %s' % (i, c))
            continue
        urls = re.findall(r'<loc>([^<]+)</loc>', b or '')
        total += len(urls)
        if len(samples) < 6 and urls:
            samples.extend(urls[:2])
        hit = [x for x in urls if 'obscure' in x.lower() or 'feng20100326' in x.lower()]
        if hit:
            ours.extend(hit)
            print('  shard %d 命中我们: %s' % (i, hit[:4]))
    print()
    print('  mcp-servers 分片总 url 数:', total)
    print('  含我们的:', ours if ours else '无')
    print()
    print('  url 形态样例:')
    for s in samples[:8]:
        print('   ', s[:120])


if __name__ == '__main__':
    main()
