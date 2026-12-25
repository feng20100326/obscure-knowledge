# -*- coding: utf-8 -*-
"""决定性检验：Glama 目录里的 server 是不是官方 MCP Registry 的镜像？

方法：从 Glama 的 sitemap 随机取 30 个 server slug，逐个查官方 Registry
（用 repository.url 反查）是否存在。若绝大多数在 Registry 里 → Glama 镜像 Registry，
那我们的条目为何被跳过才是问题；若大部分不在 → Glama 有自己的爬虫。
"""
import json
import random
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
            r = o.open(u.Request(url, headers={'User-Agent': UA,
                                               'Accept': 'application/json,text/html,*/*'}), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    # 收集 Glama 已收录 slug
    slugs = []
    for i in (1, 5, 9, 13, 17):
        c, b = get('https://glama.ai/sitemaps/mcp-servers/%d.xml' % i)
        if c != 200:
            continue
        slugs += re.findall(r'<loc>https://glama\.ai/mcp/servers/([^<]+)</loc>', b or '')
    print('Glama sitemap 收集 slug:', len(slugs))
    random.seed(42)
    sample = random.sample(slugs, min(30, len(slugs)))

    in_reg = 0
    not_in = 0
    detail = []
    for slug in sample:
        # Glama slug 是 owner/repo；官方 Registry 的 name 是 io.github.owner/repo 或其它
        owner, repo = slug.split('/', 1)
        found = False
        for cand in ('io.github.%s%%2F%s' % (owner, repo),
                     'io.github.%s%%2F%s' % (owner, repo.rstrip('/')),
                     ):
            c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers/%s/versions/latest' % cand)
            if c == 200:
                found = True
                break
        if found:
            in_reg += 1
        else:
            not_in += 1
        detail.append((slug, found))
    print()
    for slug, f in detail:
        print('  %-48s 在官方Registry=%s' % (slug[:48], '是' if f else '否'))
    print()
    print('  在官方 Registry: %d / 不在: %d' % (in_reg, not_in))
    if in_reg > not_in * 2:
        print('  → Glama 基本是官方 Registry 的镜像（收录率 %d%%）' % (in_reg * 100 // max(1, in_reg + not_in)))
    else:
        print('  → Glama 有独立爬虫来源（镜像率 %d%%）' % (in_reg * 100 // max(1, in_reg + not_in)))


if __name__ == '__main__':
    main()
