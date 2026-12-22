# -*- coding: utf-8 -*-
"""探 Glama 的社区提交入口 + 其他 MCP 聚合站的公开提交通道。"""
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


def get(url, accept='text/html,application/json,*/*'):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA, 'Accept': accept}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception as e:
            err = str(e)
    return None, err


def main():
    print('########## A. Glama 提交类 API 探测 ##########')
    for url, method in (
        ('https://glama.ai/api/mcp/servers', 'POST'),
        ('https://glama.ai/api/servers', 'POST'),
        ('https://glama.ai/api/mcp/submit', 'POST'),
        ('https://glama.ai/api/mcp/servers/import', 'POST'),
    ):
        c, b = get(url)
        print('  %-52s -> %s' % (url, c))

    print()
    print('########## B. 其他 MCP 聚合站可达性与提交入口 ##########')
    sites = [
        ('Smithery', 'https://smithery.ai/'),
        ('Smithery API', 'https://smithery.ai/api/v0/servers?search=obscure'),
        ('PulseMCP', 'https://www.pulsemcp.com/servers'),
        ('PulseMCP 搜索', 'https://www.pulsemcp.com/servers?q=obscure'),
        ('mcp.so', 'https://mcp.so/'),
        ('mcp.so 搜索', 'https://mcp.so/search?q=obscure'),
        ('MCPMarket', 'https://mcpmarket.com/'),
        ('Serverpedia', 'https://serverpedia.org/'),
        ('MCPBase', 'https://mcpbase.com/'),
    ]
    for name, url in sites:
        c, b = get(url)
        hit = 'obscure' in (b or '').lower() and 'feng20100326' in (b or '').lower()
        print('  %-16s %-52s -> %s len=%s 我们已收录=%s'
              % (name, url[:52], c, len(b) if b else 0, hit))

    print()
    print('########## C. Glama 的 Add Server 弹层是否有「无需注册的提交」选项 ##########')
    c, b = get('https://glama.ai/mcp/servers')
    if b:
        # 找 Add Server 相关的 form action / api 路径
        for m in set(re.findall(r'"(/api/[a-z0-9/_-]*)"', b)):
            if any(k in m.lower() for k in ('mcp', 'server', 'submit', 'add', 'import')):
                print('   api path:', m)
        for m in set(re.findall(r'action="([^"]+)"', b)):
            print('   form action:', m)


if __name__ == '__main__':
    main()
