# -*- coding: utf-8 -*-
"""攻 Glama 的主动路径：
1) Add Server 按钮在真实浏览器里到底给什么表单（已知是注册弹层，再确认一遍）
2) 能否用 GitHub OAuth 之外的路径触发收录
3) 抓 Glama 前端 JS 里收录判定相关的 API 路径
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


def get(url, accept='text/html,application/json,*/*'):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA, 'Accept': accept}), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    print('########## A. Glama 的 sitemap / robots（看有没有可抓取入口）##########')
    for url in ('https://glama.ai/robots.txt', 'https://glama.ai/sitemap.xml',
                'https://glama.ai/api/mcp/servers.json'):
        c, b = get(url)
        print('  %-44s -> %s len=%s' % (url[8:], c, len(b) if b else 0))
        if c == 200 and b and 'robots' in url:
            for line in b.split('\n')[:14]:
                if line.strip():
                    print('      ', line[:110])

    print()
    print('########## B. 尝试未认证的主动提交端点（只做 OPTIONS/GET 探测，不实际提交）##########')
    for url in ('https://glama.ai/api/mcp/servers',
                'https://glama.ai/api/mcp/servers/submit',
                'https://glama.ai/api/mcp/import',
                'https://glama.ai/api/mcp/claim',
                'https://glama.ai/api/mcp/scan'):
        c, b = get(url)
        print('  %-46s -> %s' % (url[8:], c))

    print()
    print('########## C. 前端 bundle 里的收录/扫描关键词 ##########')
    c, b = get('https://glama.ai/mcp/servers')
    if b:
        scripts = set(re.findall(r'src="([^"]+\.js)"', b))
        print('  页面引用的 js 数:', len(scripts))
        for s in list(scripts)[:20]:
            url = s if s.startswith('http') else 'https://glama.ai' + s
            cc, bb = get(url, 'application/javascript,*/*')
            if cc != 200 or not bb:
                continue
            for kw in ('mcpServers', 'claim', 'scan', 'crawl', 'maintainers', 'glama.json'):
                if kw.lower() in bb.lower():
                    i = bb.lower().find(kw.lower())
                    print('   [%s] %s -> %s' % (kw[:14], s[:52], bb[max(0, i - 120):i + 180].replace('\n', ' ')[:260]))
                    break


if __name__ == '__main__':
    main()
