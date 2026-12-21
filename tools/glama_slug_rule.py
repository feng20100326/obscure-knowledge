# -*- coding: utf-8 -*-
"""确认 Glama 对 io.github.* 命名空间的收录 slug 规则（用已知收录的样本反推）。"""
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
            r = o.open(u.Request(url, headers={'User-Agent': UA}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception as e:
            err = str(e)
    return None, err


def main():
    print('########## A. punkpeye README 中 io.github.* 条目的 Glama 链接形式 ##########')
    c, b = get('https://raw.githubusercontent.com/punkpeye/awesome-mcp-servers/main/README.md')
    if b:
        n = 0
        for l in b.split('\n'):
            if l.strip().startswith('- [io.github.') and 'glama.ai' in l:
                m = re.search(r'glama\.ai/mcp/servers/([^\s\)\]]+)', l)
                name = re.match(r'-\s*\[([^\]]+)\]', l)
                print('  entry name:', name.group(1) if name else '?')
                print('  glama slug:', m.group(1) if m else '?')
                print()
                n += 1
                if n >= 6:
                    break

    print('########## B. 这些 slug 是否 200 ##########')
    for slug in ('io.github.hoainho/podium-mcp', 'hoainho/podium-mcp',
                 'middle-dot-network/middle-dot-network',
                 'io.github.middle-dot-network/middle-dot-network'):
        url = 'https://glama.ai/mcp/servers/' + slug.replace('/', '%2F')
        c, b = get(url)
        t = ''
        if b:
            m = re.search(r'<title>(.*?)</title>', b, re.S)
            t = (m.group(1)[:90] if m else '')
        print('  %-55s -> %s | %s' % (slug, c, t))


if __name__ == '__main__':
    main()
