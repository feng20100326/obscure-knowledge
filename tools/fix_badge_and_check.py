# -*- coding: utf-8 -*-
"""修正 README 的 Glama 徽章 URL 格式（Glama 对 io.github.* 用 owner/repo 短格式），
并复查 Glama 收录状态。"""
import io
import os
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
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OLD = 'https://glama.ai/mcp/servers/io.github.feng20100326%2Fobscure-knowledge'
NEW = 'https://glama.ai/mcp/servers/feng20100326/obscure-knowledge'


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


def fix_badges():
    for rel in ('README.md', 'mcp/README.md'):
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        t = io.open(p, encoding='utf-8').read()
        if OLD in t:
            t = t.replace(OLD, NEW)
            with io.open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(t)
            print('FIXED badge url in', rel)
        else:
            print('ok', rel)


def check_glama():
    print()
    print('########## Glama 收录状态 ##########')
    for url in (NEW,
                NEW + '/badges/score.svg'):
        c, b = get(url)
        t = ''
        if b and '<title>' in b:
            m = re.search(r'<title>(.*?)</title>', b, re.S)
            t = m.group(1)[:110]
        if 'svg' in url:
            m2 = re.search(r'<title>(.*?)</title>', b or '', re.S)
            t = m2.group(1)[:110] if m2 else (b or '')[:110]
        print('  %-70s -> %s | %s' % (url[8:], c, t))
        if 'not listed' in (b or ''):
            print('      (尚未收录，Glama 会定期从官方 Registry 同步)')


if __name__ == '__main__':
    fix_badges()
    check_glama()
