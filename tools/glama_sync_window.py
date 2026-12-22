# -*- coding: utf-8 -*-
"""验证假设：Glama 的爬取时点导致我们被错过。
1) 取 Glama 目录页的最后更新时间
2) 找 Registry 里最近 3 天发布的条目，检查它们是否已被 Glama 收录
3) 对比我们的发布时间与 Glama 更新时间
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
    print('########## A. Glama 目录页最后更新时间 ##########')
    c, b = get('https://glama.ai/mcp/servers')
    if b:
        for pat in (r'Updated\s*([0-9]{4}-[0-9]{2}-[0-9]{2}\s*[0-9:]{4,6})',
                    r'([0-9]{4}-[0-9]{2}-[0-9]{2}\s+[0-9]{2}:[0-9]{2})'):
            m = re.search(pat, b)
            if m:
                print('  Glama 最后更新:', m.group(1))
                break
        else:
            print('  未解析到')

    print()
    print('########## B. Registry 最近发布的条目 → Glama 收录情况 ##########')
    # 拉一批带 publishedAt 的条目
    found = []
    cursor = None
    for _ in range(3):
        url = 'https://registry.modelcontextprotocol.io/v0.1/servers?limit=100'
        if cursor:
            url += '&cursor=' + cursor
        c, b = get(url)
        if c != 200:
            break
        j = json.loads(b)
        for s in j.get('servers', []):
            meta = s.get('_meta', {}).get('io.modelcontextprotocol.registry/official', {})
            pa = meta.get('publishedAt') or ''
            srv = s.get('server', {})
            if pa >= '2026-12-19':
                found.append((srv.get('name'), pa, srv))
        cursor = (j.get('metadata') or {}).get('nextCursor')
        if not cursor:
            break
    found.sort(key=lambda x: x[1], reverse=True)
    print('  近 3 天发布条目:', len(found))

    def slug_of(srv):
        for p in srv.get('packages', []):
            m = re.search(r'github\.com/([^/]+)/([^/]+)', p.get('identifier') or '')
            if m:
                return m.group(1) + '/' + m.group(2)
        m = re.search(r'github\.com/([^/]+)/([^/]+)', (srv.get('repository') or {}).get('url') or '')
        return m.group(1) + '/' + m.group(2) if m else None

    for nm, pa, srv in found[:12]:
        slug = slug_of(srv)
        if not slug:
            continue
        c2, b2 = get('https://glama.ai/mcp/servers/' + slug)
        if c2 != 200:
            st = 'HTTP %s' % c2
        elif 'not listed on Glama' in (b2 or ''):
            st = '未收录'
        else:
            m = re.search(r'<title>(.*?)</title>', b2 or '', re.S)
            t = m.group(1)[:55] if m else '?'
            st = '已收录' if 'by ' in t else '仅 author 页'
        print('  %s  %-44s %s' % (pa[:16], slug[:44], st))

    print()
    print('  我们: io.github.feng20100326/obscure-knowledge')
    print('       v1.2.0 published 2026-12-21T06:13:51Z = 北京 14:13')
    print('       v1.3.0 published 2026-12-22T06:05:36Z = 北京 14:05')


if __name__ == '__main__':
    main()
