# -*- coding: utf-8 -*-
"""聚焦：io.github.* 命名空间 + packages 的 server 是否被 Glama 收录。
同时测试两种 slug 形式（owner/repo 与 io.github.owner/repo）。"""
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


def glama_check(slug):
    c, b = get('https://glama.ai/mcp/servers/' + slug)
    if c != 200:
        return c, '404'
    if 'not listed on Glama' in (b or ''):
        return c, 'not-listed'
    m = re.search(r'<title>(.*?)</title>', b or '', re.S)
    t = m.group(1)[:60] if m else '?'
    return c, 'LISTED: ' + t


def main():
    print('########## A. Registry 里 io.github.* 且有 packages 的样本 ##########')
    c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github&limit=40')
    rows = []
    if b:
        j = json.loads(b)
        for r in j.get('servers', []):
            s = r.get('server', {})
            nm = s.get('name', '')
            if nm.startswith('io.github.') and s.get('packages'):
                rows.append(s)
    print('  样本数:', len(rows))
    for s in rows[:8]:
        nm = s['name']
        short = nm[len('io.github.'):]
        pk = (s.get('packages') or [{}])[0]
        print('  ---', nm, '| pkg:', pk.get('registryType'))
        for slug in (short, nm.replace('/', '%2F')):
            code, st = glama_check(slug)
            print('       %-46s -> %s %s' % (slug[:46], code, st))

    print()
    print('########## B. 我们的两种 slug ##########')
    for slug in ('feng20100326/obscure-knowledge', 'io.github.feng20100326%2Fobscure-knowledge'):
        code, st = glama_check(slug)
        print('  %-46s -> %s %s' % (slug[:46], code, st))

    print()
    print('########## C. Glama 搜索页里搜我们的关键词 ##########')
    for q in ('obscure-knowledge', 'obscure knowledge', 'feng20100326'):
        c, b = get('https://glama.ai/mcp/servers?query=' + q.replace(' ', '+'))
        if b:
            slugs = set(re.findall(r'href="(/mcp/servers/[^"]*obscure[^"]*)"', b, re.I))
            print('  query=%-20s -> %s 命中 %s' % (q, c, sorted(slugs)[:5] if slugs else '无'))


if __name__ == '__main__':
    main()
