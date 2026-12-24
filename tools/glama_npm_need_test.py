# -*- coding: utf-8 -*-
"""用 Glama 自己的属性筛选器验证「是否必须有 npm/PyPI 包」。

方法：用 /mcp/servers?attributes=... 筛选，分别看：
  - 有 npm 下载数的条目占比
  - 我们在「所有 server」里能否通过名字搜到（之前搜不到）
再配合第三方样本（只有 mcpb、无 npm 的 0Xflacko/justclip-mcp）验证。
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


def main():
    print('########## A. Glama 的 attributes 筛选器列表 ##########')
    c, b = get('https://glama.ai/mcp/servers')
    if b:
        attrs = sorted(set(re.findall(r'/mcp/servers\?attributes=([a-z%3A\-]+)', b)))
        print('  可用属性筛选:', attrs[:30])

    print()
    print('########## B. 只看有 npm 下载数的条目数 vs 总数 ##########')
    c, b = get('https://glama.ai/mcp/servers')
    if b:
        m = re.search(r'([\d,]+)\s+servers', b)
        total = m.group(1) if m else '?'
        print('  目录总数:', total)
        for key, label in (('npm', 'npm'), ('pypi', 'pypi'), ('stars', 'stars')):
            mm = re.search(r'([\d,]+)\s+' + key, b, re.I)
            print('  含 %-6s 的条目数: %s' % (label, mm.group(1) if mm else '?'))

    print()
    print('########## C. 用 Glama 的站内搜索找「只有 mcpb 无 npm」的样本 ##########')
    for slug in ('0Xflacko/justclip-mcp', 'alchemyleads-seo/alchemyagent-claude-plugin'):
        c, b = get('https://glama.ai/mcp/servers/' + slug)
        if c != 200:
            print('  %-44s HTTP %s' % (slug, c))
            continue
        t = re.sub(r'<[^>]+>', ' ', b or '')
        t = re.sub(r'\s+', ' ', t)
        has_npm = 'Weekly npm Downloads' in t
        has_pypi = 'Weekly PyPI Downloads' in t
        tools = len(set(re.findall(r'/mcp/servers/[^"]+/tools/([a-zA-Z0-9_-]+)', b or '')))
        print('  %-44s npm下载=%s pypi下载=%s 工具数=%d' % (slug[:44], has_npm, has_pypi, tools))

    print()
    print('########## D. 我们在 Glama 搜索里的表现（多种写法）##########')
    for q in ('feng20100326', 'obscure', 'Obscure Knowledge', '偏门'):
        c, b = get('https://glama.ai/mcp/servers?query=' + u.quote(q))
        if c != 200:
            print('  query=%-18s HTTP %s' % (q, c))
            continue
        hits = sorted(set(re.findall(r'href="(/mcp/servers/[^"]*)"', b)))[:5]
        n = len(re.findall(r'href="/mcp/servers/[a-zA-Z0-9._%-]+/[a-zA-Z0-9._%-]+"', b))
        print('  query=%-18s 链接数=%d 样例=%s' % (q, n, hits[:3]))


if __name__ == '__main__':
    main()
