# -*- coding: utf-8 -*-
"""验证「工具数量」是否为 Glama 收录判据。

已知：0Xflacko/justclip-mcp 26 个工具被收录；alchemyagent 0 个工具也被收录（工具页为空）。
我们的 server 有 3 个工具。
先统计已收录样本的工具数分布，看是否有下限。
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
SAMPLES = ['0Xflacko/justclip-mcp', 'alchemyleads-seo/alchemyagent-claude-plugin',
           '06ketan/slideshot', '0gfoundation/0gm-memory', '07ketan/medium-ops',
           '007-cloud-star/metaworkbench-mcp', 'social-freak-ltd/socialfetch-mcp',
           'tribunl/tribunl-mcp']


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


def main():
    print('%-46s %-8s %-8s %-8s' % ('repo', '收录', '工具数', 'npm下载'))
    counts = []
    for slug in SAMPLES:
        c, b = get('https://glama.ai/mcp/servers/' + slug)
        if c != 200:
            print('%-46s HTTP %s' % (slug[:46], c))
            continue
        tools = len(set(re.findall(r'/mcp/servers/[^"]+/tools/([a-zA-Z0-9_-]+)', b or '')))
        has_npm = 'Weekly npm Downloads' in (b or '')
        counts.append(tools)
        print('%-46s %-8s %-8s %-8s' % (slug[:46], 'Y', tools, 'Y' if has_npm else '-'))
    if counts:
        counts.sort()
        print()
        print('  工具数分布: 最小 %d, 中位 %d, 最大 %d' % (
            counts[0], counts[len(counts) // 2], counts[-1]))
        print('  我们: 3 个工具 → 不在低端（样本最低 %d）' % min(counts))
        print('  → 工具数不是必要条件（alchemyagent 0 个工具也被收录）')


if __name__ == '__main__':
    main()
