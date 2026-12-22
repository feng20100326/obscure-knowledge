# -*- coding: utf-8 -*-
"""决定性验证：Registry 里「只有 packages 无 remotes」的 server 是否被 Glama 收录。
若全部未被收录 → Glama 只索引 remote 型，stdio 型进不去（需公网 HTTP 端点）。"""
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


def collect(cursor=None, pages=5):
    out = []
    for _ in range(pages):
        url = 'https://registry.modelcontextprotocol.io/v0.1/servers?limit=100'
        if cursor:
            url += '&cursor=' + cursor
        c, b = get(url)
        if c != 200:
            break
        j = json.loads(b)
        for s in j.get('servers', []):
            srv = s.get('server', {})
            out.append(srv)
        cursor = (j.get('metadata') or {}).get('nextCursor')
        if not cursor:
            break
    return out


def glama_slug(srv):
    """从 server 推导 Glama slug。"""
    pkgs = srv.get('packages', [])
    for p in pkgs:
        ident = p.get('identifier') or ''
        m = re.search(r'github\.com/([^/]+)/([^/]+)', ident)
        if m:
            return m.group(1) + '/' + m.group(2)
    repo = (srv.get('repository') or {}).get('url') or ''
    m = re.search(r'github\.com/([^/]+)/([^/]+)', repo)
    if m:
        return m.group(1) + '/' + m.group(2)
    return None


def main():
    servers = collect()
    print('采样 Registry 条目:', len(servers))

    pkg_only = [s for s in servers if s.get('packages') and not s.get('remotes')]
    with_remote = [s for s in servers if s.get('remotes')]
    print('有 packages 无 remotes:', len(pkg_only), '| 有 remotes:', len(with_remote))

    print()
    print('########## A. 有 packages 无 remotes 的样本 → Glama 有没有页 ##########')
    hit = miss = 0
    for s in pkg_only[:10]:
        slug = glama_slug(s)
        if not slug:
            continue
        c, b = get('https://glama.ai/mcp/servers/' + slug)
        listed = c == 200 and 'not listed on Glama' not in (b or '')
        if listed:
            hit += 1
        else:
            miss += 1
        print('  %-46s pkg=%-8s -> Glama %s %s' % (
            slug, (s.get('packages') or [{}])[0].get('registryType'),
            c, '已收录' if listed else '未收录'))
    print('  命中 %d / 未命中 %d' % (hit, miss))

    print()
    print('########## B. 有 remotes 的样本 → Glama 有没有页 ##########')
    hit2 = miss2 = 0
    for s in with_remote[:10]:
        slug = glama_slug(s)
        if not slug:
            continue
        c, b = get('https://glama.ai/mcp/servers/' + slug)
        listed = c == 200 and 'not listed on Glama' not in (b or '')
        if listed:
            hit2 += 1
        else:
            miss2 += 1
        print('  %-46s remote=%-14s -> Glama %s %s' % (
            slug, (s.get('remotes') or [{}])[0].get('type'),
            c, '已收录' if listed else '未收录'))
    print('  命中 %d / 未命中 %d' % (hit2, miss2))

    print()
    print('=== 结论 ===')
    if miss > hit and hit2 > miss2:
        print('  Glama 只收录带 remotes（remote 型）的 server；纯 stdio/packages 型进不去')
        print('  → 要进 Glama，必须提供公网可访问的 streamable-http 端点')
    else:
        print('  结论不明确，需要更多样本')


if __name__ == '__main__':
    main()
