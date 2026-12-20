# -*- coding: utf-8 -*-
"""看 YuzeHao2023 与 TensorBlock 两个列表的 README 格式与分类。"""
import re
import ssl
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler({'http': 'http://127.0.0.1:7897',
                                   'https': 'http://127.0.0.1:7897'}),
                   u.HTTPSHandler(context=CTX)),
]
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36'}


def get(url):
    for op in OPENERS:
        try:
            r = op.open(u.Request(url, headers=UA), timeout=45)
            return r.status, r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return 0, ''


def show(repo):
    print('=' * 78)
    print('REPO', repo)
    for f in ('README.md', 'README-zh.md', 'README_CN.md', 'README_zh.md'):
        c, b = get('https://raw.githubusercontent.com/%s/main/%s' % (repo, f))
        if c != 200:
            c, b = get('https://raw.githubusercontent.com/%s/master/%s' % (repo, f))
        if c != 200:
            continue
        print('--- %s (%dB) ---' % (f, len(b)))
        cats = re.findall(r'^#{2,4}\s*(.+)$', b, re.M)
        print('  分类:', [c.strip()[:40] for c in cats][:22])
        # 条目样例
        n = 0
        for l in b.split('\n'):
            if re.match(r'^\s*[-*]\s*\[', l):
                print('  样例:', l.strip()[:160])
                n += 1
                if n >= 3:
                    break
        # 是否有表格格式条目
        rows = [l for l in b.split('\n') if l.startswith('|') and 'http' in l]
        if rows:
            print('  表格行样例:', rows[0][:170])
        print('  查重 obscure:', 'obscure' in b.lower(),
              '| feng20100326:', 'feng20100326' in b.lower())
        if f == 'README.md':
            globals()['LAST_' + repo.replace('/', '_').replace('-', '_')] = b
        break


for r in ('YuzeHao2023/Awesome-MCP-Servers', 'TensorBlock/awesome-mcp-servers'):
    show(r)
