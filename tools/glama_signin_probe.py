# -*- coding: utf-8 -*-
"""查 Glama 登录端点与注册后的状态。

已知：POST /api/authentication/sign-up 返回
"You already have an account with this email address. Sign in instead."
→ 账号已创建。查登录端点与是否需要邮箱验证。
"""
import json
import ssl
import urllib.parse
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


def post_form(url, data):
    body = urllib.parse.urlencode(data).encode()
    h = {'User-Agent': UA, 'Accept': 'application/json',
         'Content-Type': 'application/x-www-form-urlencoded',
         'Referer': 'https://glama.ai/sign-in'}
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, data=body, headers=h, method='POST'), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    email = '3xclsjfjtm4z4@sharklasers.com'
    print('########## A. 试登录端点 ##########')
    for url in ('https://glama.ai/api/authentication/sign-in',
                'https://glama.ai/api/authentication/login'):
        c, b = post_form(url, {'email': email, 'password': 'Gl4ma!Ok2026#9x'})
        print('  %-46s -> %s %s' % (url[8:], c, (b or '')[:260].replace('\n', ' ')))

    print()
    print('########## B. 查 sign-in 页面的表单 action ##########')
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://glama.ai/sign-in', headers={'User-Agent': UA}), timeout=60)
            b = r.read().decode('utf-8', 'ignore')
            import re
            acts = sorted(set(re.findall(r'action="([^"]+)"', b)))
            print('  form actions:', acts[:8])
            paths = sorted(set(re.findall(r'"(/api/authentication/[^"]+)"', b)))
            print('  api paths:', paths[:8])
            break
        except Exception as e:
            print('  err', e)

    print()
    print('########## C. 是否有 resend-verification 端点 ##########')
    for path in ('resend-verification', 'verify-email', 'send-verification'):
        c, b = post_form('https://glama.ai/api/authentication/' + path, {'email': email})
        print('  %-24s -> %s %s' % (path, c, (b or '')[:180].replace('\n', ' ')))


if __name__ == '__main__':
    main()
