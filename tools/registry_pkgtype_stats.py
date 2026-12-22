# -*- coding: utf-8 -*-
"""决定性验证：官方 Registry 里 mcpb 类型条目，Glama 是否收录。
若 Registry 有 mcpb 条目但 Glama 没有 → Glama 不认 mcpb（需要 npm 路线）
若 Glama 有 mcpb 条目 → 只是同步时点问题，等就行。"""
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


def collect_mcpb(n_pages=6):
    """翻页收集 Registry 里的 mcpb 条目。"""
    out = []
    cursor = None
    for _ in range(n_pages):
        url = 'https://registry.modelcontextprotocol.io/v0.1/servers?limit=100'
        if cursor:
            url += '&cursor=' + cursor
        c, b = get(url)
        if c != 200:
            break
        j = json.loads(b)
        for s in j.get('servers', []):
            srv = s.get('server', {})
            for p in srv.get('packages', []):
                if p.get('registryType') == 'mcpb':
                    out.append((srv.get('name'), p.get('identifier')))
        cursor = (j.get('metadata') or {}).get('nextCursor')
        if not cursor:
            break
    return out


def main():
    print('########## A. Registry 里的 mcpb 条目 ##########')
    mcpb = collect_mcpb()
    print('  收集到 mcpb 条目:', len(mcpb))
    for nm, ident in mcpb[:12]:
        print('   -', nm)
        print('     ', (ident or '')[:100])

    if not mcpb:
        print('  → Registry 里目前没有 mcpb 条目（我们是第一个）')
        return

    print()
    print('########## B. 这些 mcpb 条目在 Glama 是否有独立页 ##########')
    hit = 0
    miss = 0
    for nm, ident in mcpb[:8]:
        # mcpb identifier 是 GitHub release URL → owner/repo
        m = re.search(r'github\.com/([^/]+)/([^/]+)/releases', ident or '')
        if not m:
            continue
        owner, repo = m.group(1), m.group(2)
        c, b = get('https://glama.ai/mcp/servers/%s/%s' % (owner, repo))
        title = ''
        mm = re.search(r'<title>(.*?)</title>', b or '', re.S)
        if mm:
            title = mm.group(1)[:70]
        listed = c == 200 and 'not listed on Glama' not in (b or '')
        if listed:
            hit += 1
        else:
            miss += 1
        print('  %-40s -> %s | %s' % (owner + '/' + repo, c, title or '404'))
    print('  命中 %d / 未命中 %d' % (hit, miss))

    print()
    print('########## C. Glama 目录页最后更新时间 ##########')
    c, b = get('https://glama.ai/mcp/servers')
    if b:
        m = re.search(r'([\d,]+)\s+servers\.\s*Updated\s*([^<]{4,40})', b)
        if m:
            print('  servers=%s  Updated=%s' % (m.group(1), m.group(2).strip()))
        else:
            i = b.find('Updated')
            print('  ', re.sub(r'<[^>]+>', ' ', b[max(0, i - 120):i + 80]).strip()[:200] if i > 0 else '未找到')


if __name__ == '__main__':
    main()
