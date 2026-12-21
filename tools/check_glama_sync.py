# -*- coding: utf-8 -*-
"""确认 Glama 收录状态：徽章内容、API 列表、是否已有独立页面。"""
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
    print('########## A. 徽章 SVG 内容（判断是真徽章还是空徽章）##########')
    c, b = get('https://glama.ai/mcp/servers/io.github.feng20100326/obscure-knowledge/badges/score.svg',
               'image/svg+xml,*/*')
    print('HTTP', c)
    print((b or '')[:600])

    print()
    print('########## B. 对照：一个已收录服务器的徽章 ##########')
    c, b = get('https://glama.ai/mcp/servers/hoainho/podium-mcp/badges/score.svg', 'image/svg+xml,*/*')
    print('HTTP', c)
    print((b or '')[:600])

    print()
    print('########## C. Glama 搜索 API / 数据接口 ##########')
    for url in ('https://glama.ai/api/mcp/servers?query=obscure-knowledge&limit=5',
                'https://glama.ai/api/servers?search=obscure',
                'https://glama.ai/mcp/servers?q=obscure-knowledge'):
        c, b = get(url)
        print('---', url, '->', c, 'len=', len(b) if b else 0)
        if b and 'obscure' in b.lower():
            for m in re.finditer(r'[^"]*obscure[^"]*', b, re.I):
                s = m.group(0)
                if len(s) < 200:
                    print('     ', s[:180])

    print()
    print('########## D. Glama 收录页（author 查询）里我们的条目状态 ##########')
    c, b = get('https://glama.ai/mcp/servers/io.github.feng20100326%2Fobscure-knowledge')
    if b:
        # 找 0 results / no results 提示
        for kw in ('No results', 'no results', '0 servers', 'not found', 'No servers'):
            if kw in b:
                print('  page contains:', kw)
        # 找评分/下载/更新时间等字段
        for kw in ('Quality Score', 'Downloads', 'Updated', 'qualityScore', 'score'):
            i = b.find(kw)
            if i > 0:
                print('  [%s] %s' % (kw, re.sub(r'<[^>]+>', ' ', b[max(0, i - 120): i + 220]).strip()[:240]))


if __name__ == '__main__':
    main()
