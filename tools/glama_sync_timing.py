# -*- coding: utf-8 -*-
"""查 Glama 的同步周期：对比已收录 mcpb 条目的 publishedAt 与 Glama 收录时间；
并确认我们 v1.3.0 发布后 Glama 何时能收录。"""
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


def get(url, accept='application/json,text/html,*/*'):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA, 'Accept': accept}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    print('########## A. 已知 mcpb 样本的发布时间 vs Glama 收录时间 ##########')
    c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers/ai.alchemyagent%2Falchemyagent/versions')
    if c == 200:
        j = json.loads(b)
        for s in j.get('servers', []):
            meta = s.get('_meta', {}).get('io.modelcontextprotocol.registry/official', {})
            print('  version=%s publishedAt=%s' % (s['server'].get('version'), meta.get('publishedAt')))

    print()
    print('########## B. Glama 页面上该样本的收录时间戳 ##########')
    c, b = get('https://glama.ai/mcp/servers/alchemyleads-seo/alchemyagent-claude-plugin')
    if b:
        # 找 "Updated" 或 createdAt
        for pat in (r'"createdAt\\?":\\?"([^"\\]{10,30})',
                    r'"updatedAt\\?":\\?"([^"\\]{10,30})',
                    r'Added[^<]{0,20}(\d{4}-\d{2}-\d{2})'):
            for m in re.finditer(pat, b):
                print('  ', pat[:28], '->', m.group(1))
        m = re.search(r'<title>(.*?)</title>', b, re.S)
        print('  title:', m.group(1)[:80] if m else '')

    print()
    print('########## C. Glama 目录页 Updated 时间（多次解析）##########')
    c, b = get('https://glama.ai/mcp/servers')
    if b:
        for pat in (r'Updated\s*([0-9]{4}-[0-9]{2}-[0-9]{2}\s*[0-9:]{4,6})',
                    r'([0-9]{4}-[0-9]{2}-[0-9]{2}\s+[0-9]{2}:[0-9]{2})\s*UTC',
                    r'servers\.\s*Updated[^0-9]{0,20}([0-9\-: ]{10,20})'):
            for m in re.finditer(pat, b):
                print('  ->', m.group(1).strip())
                break

    print()
    print('########## D. 我们现在在 Glama 的状态 ##########')
    for slug in ('feng20100326/obscure-knowledge',
                 'io.github.feng20100326%2Fobscure-knowledge'):
        c, b = get('https://glama.ai/mcp/servers/' + slug)
        m = re.search(r'<title>(.*?)</title>', b or '', re.S)
        print('  %-46s -> %s | %s' % (slug, c, (m.group(1)[:70] if m else '')))


if __name__ == '__main__':
    main()
