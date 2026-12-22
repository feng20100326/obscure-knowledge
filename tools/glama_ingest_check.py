# -*- coding: utf-8 -*-
"""验证 Glama 的收录机制：io.github.* 服务器在官方 Registry 里是什么形态、是否被 Glama 收录。"""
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
        except Exception as e:
            err = str(e)
    return None, err


def main():
    print('########## A. 官方 Registry 里 io.github.* 条目的形态 ##########')
    c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github&limit=30')
    if b:
        try:
            j = json.loads(b)
            rows = j.get('servers', [])
            print('  取到', len(rows), '条')
            pkg_types = {}
            has_remote = 0
            for r in rows:
                s = r.get('server', {})
                pkgs = s.get('packages', [])
                if s.get('remotes'):
                    has_remote += 1
                for p in pkgs:
                    t = p.get('registryType')
                    pkg_types[t] = pkg_types.get(t, 0) + 1
            print('  包类型分布:', pkg_types)
            print('  带 remotes 的:', has_remote, '/', len(rows))
            # 打印几个样本
            for r in rows[:4]:
                s = r.get('server', {})
                pk = [(p.get('registryType'), p.get('identifier')) for p in s.get('packages', [])]
                print('   -', s.get('name'), '| packages:', pk, '| remotes:', bool(s.get('remotes')))
        except Exception as e:
            print('  parse err', e, b[:200])

    print()
    print('########## B. middle-dot-network（Glama 上有 io.github.* 条目）##########')
    c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers/io.github.middle-dot-network%2Fmiddledotnetwork/versions/latest')
    if c == 200:
        try:
            s = json.loads(b)['server']
            print('  name:', s.get('name'))
            print('  packages:', [(p.get('registryType'), p.get('identifier')) for p in s.get('packages', [])])
            print('  remotes:', s.get('remotes'))
        except Exception as e:
            print('  ', b[:400])
    else:
        print('  HTTP', c)
        c2, b2 = get('https://registry.modelcontextprotocol.io/v0.1/servers?search=middle-dot&limit=5')
        print('  search ->', c2)
        if b2:
            try:
                j = json.loads(b2)
                for r in j.get('servers', [])[:5]:
                    s = r.get('server', {})
                    print('   -', s.get('name'), '| packages:',
                          [(p.get('registryType'), p.get('identifier')) for p in s.get('packages', [])])
            except Exception:
                print(b2[:300])

    print()
    print('########## C. Glama 目录页的更新时间与收录说明 ##########')
    c, b = get('https://glama.ai/mcp')
    if b:
        txt = re.sub(r'<[^>]+>', ' ', b)
        txt = re.sub(r'\s+', ' ', txt)
        for kw in ('updated daily', 'Updated', 'every day', 'hourly', 'sync'):
            i = txt.find(kw)
            if i > 0:
                print('  [%s] %s' % (kw, txt[max(0, i - 200): i + 260].strip()[:420]))
                print()
                break


if __name__ == '__main__':
    main()
