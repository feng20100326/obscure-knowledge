# -*- coding: utf-8 -*-
"""验证 Glama 收录是否依赖 npm：抽样已收录条目，看它们是否都有 npm 包。"""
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
    print('########## A. Glama 搜索页里的条目卡片结构 ##########')
    c, b = get('https://glama.ai/mcp/servers?query=knowledge')
    if b:
        # 抓 "Weekly npm Downloads" 出现的次数与条目 slug
        slugs = re.findall(r'href="(/mcp/servers/[a-zA-Z0-9._%-]+/[a-zA-Z0-9._%-]+)"', b)
        uniq = sorted(set(slugs))
        print('  短形式 slug 数:', len(uniq))
        for s in uniq[:8]:
            print('   ', s)
        print('  含 npm Downloads 字样:', b.count('Weekly npm Downloads'))

    print()
    print('########## B. 抽样：Glama 已收录但 Registry 无包的 io.github.* 是否有独立页 ##########')
    c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github&limit=30')
    names = []
    if b:
        j = json.loads(b)
        for r in j.get('servers', []):
            s = r.get('server', {})
            nm = s.get('name', '')
            if nm.startswith('io.github.'):
                names.append((nm, bool(s.get('packages')), bool(s.get('remotes'))))
    print('  Registry 里 io.github.* 共 %d 条，前 8 条形态：' % len(names))
    for nm, hasp, hasr in names[:8]:
        print('    %-58s packages=%s remotes=%s' % (nm, hasp, hasr))

    print()
    print('########## C. 检查 npm 上我们这类包名是否可查（判断 Glama 是否需要 npm 身份）##########')
    for q in ('obscure-knowledge', 'obscure-knowledge-mcp'):
        c, b = get('https://registry.npmjs.org/-/v1/search?text=%s&size=3' % q, 'application/json')
        try:
            j = json.loads(b)
            objs = j.get('objects', [])
            print('  npm 搜索 %-24s -> %s 命中 %d 条' % (q, c, len(objs)))
            for o in objs[:3]:
                print('     ', o['package']['name'], o['package'].get('version'))
        except Exception as e:
            print('  npm 搜索 %-24s -> %s parse err %s' % (q, c, str(e)[:80]))


if __name__ == '__main__':
    main()
