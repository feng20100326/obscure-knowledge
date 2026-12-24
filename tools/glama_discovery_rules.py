# -*- coding: utf-8 -*-
"""查 Glama 的发现机制说明：官方文档/博客里怎么描述「哪些仓库会被收录」。

目标：找到权威规则而不是继续猜判据。
"""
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
            r = o.open(u.Request(url, headers={'User-Agent': UA}), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def plain(b):
    b = re.sub(r'<script.*?</script>', ' ', b or '', flags=re.S)
    b = re.sub(r'<style.*?</style>', ' ', b, flags=re.S)
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', b)).strip()


def main():
    print('########## A. Glama 官方页面里的收录规则说明 ##########')
    for url in ('https://glama.ai/mcp',
                'https://glama.ai/mcp/servers',
                'https://glama.ai/about',
                'https://glama.ai/faq'):
        c, b = get(url)
        if c != 200:
            print('  %-38s -> %s' % (url[8:], c))
            continue
        t = plain(b)
        print('  --- %s ---' % url[8:])
        for kw in ('GitHub', 'index', 'crawl', 'discover', 'appear', 'submit', 'add'):
            i = t.lower().find(kw.lower())
            if i > 0:
                seg = t[max(0, i - 220):i + 420]
                if 'github' in seg.lower() or 'appear' in seg.lower() or 'submit' in seg.lower():
                    print('     ', seg[:600])
                    print()
                    break

    print('########## B. Glama 博客里的收录说明 ##########')
    c, b = get('https://glama.ai/blog')
    if c == 200:
        links = sorted(set(re.findall(r'href="(/blog/[^"]+)"', b)))
        print('  博客文章:', links[:12])

    print()
    print('########## C. 收录判定：我们的仓库与样本在 GitHub 侧的差异总表 ##########')
    print('  （已在前几轮逐项排查，本轮只确认是否有遗漏项）')
    for repo in ('06ketan/slideshot', 'feng20100326/obscure-knowledge'):
        c, b = get('https://api.github.com/repos/%s' % repo)
        print('  %-40s HTTP %s' % (repo, c))


if __name__ == '__main__':
    main()
