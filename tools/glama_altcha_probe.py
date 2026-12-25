# -*- coding: utf-8 -*-
"""探测 Glama 注册表单的 Altcha 挑战结构，为自动求解做准备。

Altcha 是公开算法：sha256 前导零。挑战接口返回 challenge + salt，
解出后提交 payload（base64 的 {algorithm, challenge, number, salt, signature}）。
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
    print('########## A. Glama 页面里的 altcha 相关资源 ##########')
    c, b = get('https://glama.ai/mcp/servers')
    if b:
        for m in sorted(set(re.findall(r'["\']([^"\']*altcha[^"\']*)["\']', b, re.I)))[:12]:
            print('  ', m[:140])
        for m in sorted(set(re.findall(r'(https?://[^"\'\s]*altcha[^"\'\s]*)', b, re.I)))[:8]:
            print('  url:', m[:140])

    print()
    print('########## B. 试 Altcha 挑战端点 ##########')
    for url in ('https://glama.ai/api/altcha/challenge',
                'https://glama.ai/api/authentication/altcha',
                'https://altcha.org/api/challenge'):
        c, b = get(url)
        print('  %-46s -> %s %s' % (url[8:54], c, (b or '')[:200].replace('\n', ' ')))

    print()
    print('########## C. 注册表单提交需要的字段 ##########')
    c, b = get('https://glama.ai/api/authentication/sign-up')
    print('  GET sign-up ->', c, (b or '')[:160])
    # 405 表示端点存在（只接受 POST）
    for payload in ({}, {'name': 'x', 'email': 'x@y.z'}):
        body = json.dumps(payload).encode()
        for o in OPENERS:
            try:
                r = o.open(u.Request('https://glama.ai/api/authentication/sign-up', data=body,
                                     headers={'User-Agent': UA, 'Content-Type': 'application/json',
                                              'Accept': 'application/json'}, method='POST'), timeout=60)
                print('  POST %s -> %s %s' % (payload, r.getcode(), r.read()[:200]))
                break
            except urllib.error.HTTPError as e:
                print('  POST %s -> %s %s' % (payload, e.code, e.read()[:220]))
                break
            except Exception:
                pass


if __name__ == '__main__':
    main()
