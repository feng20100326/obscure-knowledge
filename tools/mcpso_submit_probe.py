# -*- coding: utf-8 -*-
"""看 mcp.so /submit 的提交表单：需要什么字段、是否要登录。"""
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
    c, b = get('https://mcp.so/submit')
    print('=== /submit ->', c, 'len', len(b) if b else 0)
    if not b:
        return
    txt = re.sub(r'<script.*?</script>', ' ', b, flags=re.S)
    txt = re.sub(r'<style.*?</style>', ' ', txt, flags=re.S)
    plain = re.sub(r'<[^>]+>', '\n', txt)
    lines = [l.strip() for l in plain.split('\n') if l.strip()]
    print('--- 页面文本（前 60 行）---')
    for l in lines[:60]:
        print('  ', l[:150])

    print()
    print('--- 表单元素 ---')
    for m in re.findall(r'<(?:input|textarea|select)[^>]*>', b)[:25]:
        print('  ', m[:200])
    print()
    print('--- 关键文案 ---')
    for kw in ('GitHub', 'repository', 'npm', 'Sign in', 'login', 'Log in', 'submit'):
        i = b.find(kw)
        if i > 0:
            seg = re.sub(r'<[^>]+>', ' ', b[max(0, i - 200):i + 260])
            print('  [%s] %s' % (kw, re.sub(r'\s+', ' ', seg).strip()[:300]))


if __name__ == '__main__':
    main()
