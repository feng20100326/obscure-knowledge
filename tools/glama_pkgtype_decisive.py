# -*- coding: utf-8 -*-
"""决定性验证：Glama 收录是否只认 npm/pypi 包型（我们的 mcpb-only 可能因此不被收录）。

方法：从官方 Registry 翻大量条目，筛出 mcpb 型的，逐个查 Glama 是否有独立页；
同时统计 npm/pypi 型的收录率作对照。
"""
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


def glama_indexed(slug):
    c, b = get('https://glama.ai/mcp/servers/' + slug)
    if c != 200:
        return False
    if 'not listed on Glama' in (b or ''):
        return False
    m = re.search(r'<title>(.*?)</title>', b or '', re.S)
    t = m.group(1) if m else ''
    return ' by ' in t and 'author:' not in t


def slug_of(srv):
    for p in srv.get('packages', []):
        m = re.search(r'github\.com/([^/]+)/([^/]+)', p.get('identifier') or '')
        if m:
            return m.group(1) + '/' + m.group(2)
    m = re.search(r'github\.com/([^/]+)/([^/]+)', (srv.get('repository') or {}).get('url') or '')
    return m.group(1) + '/' + m.group(2) if m else None


def main():
    # 收集大量条目
    servers = []
    for q in ('mcp', 'server', 'io.github.', 'knowledge', 'tool', 'api', 'search', 'data'):
        c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers?search=%s&limit=100' % q)
        if c != 200:
            continue
        try:
            j = json.loads(b)
        except Exception:
            continue
        for s in j.get('servers', []):
            srv = s.get('server', {})
            nm = srv.get('name', '')
            if nm.startswith('io.github.'):
                servers.append(srv)
    # 去重
    seen = set()
    uniq = []
    for s in servers:
        if s.get('name') in seen:
            continue
        seen.add(s.get('name'))
        uniq.append(s)
    print('收集 io.github.* 条目:', len(uniq))

    mcpb = [s for s in uniq if any(p.get('registryType') == 'mcpb' for p in s.get('packages', []))]
    npmpy = [s for s in uniq if any(p.get('registryType') in ('npm', 'pypi') for p in s.get('packages', []))]
    print('  mcpb 型:', len(mcpb), '| npm/pypi 型:', len(npmpy))

    print()
    print('=== A. mcpb 型逐个查 Glama ===')
    hit = 0
    for s in mcpb[:14]:
        slug = slug_of(s)
        if not slug:
            continue
        ok = glama_indexed(slug)
        hit += ok
        has_remote = bool(s.get('remotes'))
        print('  %-44s remote=%-6s Glama=%s' % (slug[:44], 'Y' if has_remote else '-',
                                                  '收录' if ok else '无'))
    print('  mcpb 收录率: %d/%d' % (hit, min(14, len(mcpb))))

    print()
    print('=== B. npm/pypi 型对照组 ===')
    hit2 = 0
    n2 = 0
    for s in npmpy[:12]:
        slug = slug_of(s)
        if not slug:
            continue
        n2 += 1
        ok = glama_indexed(slug)
        hit2 += ok
        print('  %-44s Glama=%s' % (slug[:44], '收录' if ok else '无'))
    print('  npm/pypi 收录率: %d/%d' % (hit2, n2))


if __name__ == '__main__':
    main()
