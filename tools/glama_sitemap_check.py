# -*- coding: utf-8 -*-
"""查 Glama sitemap 的 mcp-servers 分片：里面有没有我们、收录条目长什么样。"""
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
    print('=== A. sitemap 索引里有哪些分片 ===')
    c, b = get('https://glama.ai/sitemap.xml')
    shards = re.findall(r'<loc>([^<]+)</loc>', b or '')
    for s in shards:
        print('  ', s)

    print()
    print('=== B. mcp-servers 分片里有没有我们 ===')
    for shard in shards:
        if 'mcp-server' not in shard:
            continue
        cc, bb = get(shard)
        urls = re.findall(r'<loc>([^<]+)</loc>', bb or '')
        print('  %s -> %s, %d 条 url' % (shard.split('/')[-1], cc, len(urls)))
        ours = [x for x in urls if 'obscure' in x.lower() or 'feng20100326' in x.lower()]
        print('     含我们:', ours[:5] if ours else '无')
        if urls:
            print('     样例:')
            for u2 in urls[:5]:
                print('       ', u2[:110])
            # 找一个已收录的 io.github.* 看 url 形态
            ig = [x for x in urls if 'io.github' in x.lower()]
            print('     含 io.github 的:', len(ig))
            for u2 in ig[:3]:
                print('       ', u2[:120])


if __name__ == '__main__':
    main()
