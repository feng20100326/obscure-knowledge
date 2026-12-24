# -*- coding: utf-8 -*-
"""决定性验证：Glama 收录与 Registry 记录的「remotes」字段是否强相关。

假设：Glama 只能收录/探测带 streamable-http 端点的服务器（它要真正连上去），
纯 stdio（packages-only）不被收录。
方法：拉一批官方 Registry 条目，逐个用正确的 slug 查 Glama，统计相关性。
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
                                               'Accept': 'application/json,text/html,*/*'}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def glama_indexed(slug):
    """Glama 真正有独立页的判据：title 形如 'name by owner | Glama'。"""
    c, b = get('https://glama.ai/mcp/servers/' + slug)
    if c != 200:
        return False, 'HTTP %s' % c
    if 'not listed on Glama' in (b or ''):
        return False, 'not-listed'
    m = re.search(r'<title>(.*?)</title>', b or '', re.S)
    t = m.group(1) if m else ''
    if ' by ' in t and 'author:' not in t:
        return True, t[:44]
    return False, '仅author页'


def main():
    # 收集 Registry 条目（用 search 拉多批，避免翻页 cursor 编码问题）
    rows = []
    for q in ('io.github.', 'mcp', 'knowledge', 'server', 'tool', 'api'):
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
            if not nm.startswith('io.github.'):
                continue
            slug = nm[len('io.github.'):]
            if any(r[0] == slug for r in rows):
                continue
            rows.append((slug, bool(srv.get('remotes')), bool(srv.get('packages')),
                         [p.get('registryType') for p in srv.get('packages', [])]))
    print('收集 io.github.* 条目:', len(rows))

    has_remote_hit = has_remote_miss = no_remote_hit = no_remote_miss = 0
    tested = 0
    print()
    print('%-46s %-8s %-8s %-8s %s' % ('slug', 'remotes', 'packages', 'Glama', 'pkgTypes'))
    for slug, has_r, has_p, types in rows[:34]:
        if tested >= 26:
            break
        ok, info = glama_indexed(slug)
        tested += 1
        if has_r:
            has_remote_hit += ok
            has_remote_miss += (not ok)
        else:
            no_remote_hit += ok
            no_remote_miss += (not ok)
        print('%-46s %-8s %-8s %-8s %s' % (slug[:46], 'Y' if has_r else '-',
                                              'Y' if has_p else '-', '收录' if ok else '无', types))

    print()
    print('=== 相关性 ===')
    print('  带 remotes:  收录 %d / 未收录 %d' % (has_remote_hit, has_remote_miss))
    print('  无 remotes:  收录 %d / 未收录 %d' % (no_remote_hit, no_remote_miss))
    if has_remote_hit and not no_remote_hit:
        print('  → 结论：Glama 只收录带 remotes（HTTP 端点）的服务器')
    elif no_remote_hit:
        print('  → 结论：无 remotes 也能被收录，remotes 不是必要条件')
    else:
        print('  → 结论：样本不足，需扩大')


if __name__ == '__main__':
    main()
