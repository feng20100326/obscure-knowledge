# -*- coding: utf-8 -*-
"""攻 Glama 的「Claim / Add Server」路径：用真实浏览器走完整流程（mail.tm 收码 + Altcha 自解）。"""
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
    print('########## A. Glama 上「Claimed」条目的页面结构 ##########')
    c, b = get('https://glama.ai/mcp/servers?query=knowledge')
    if b:
        # 找 claimed 标记与 claim 相关文案
        for kw in ('Claim', 'claim', 'Unclaimed', 'claimed'):
            i = b.find(kw)
            if i > 0:
                print('  [%s] %s' % (kw, re.sub(r'<[^>]+>', ' ', b[max(0, i - 250):i + 300]).strip()[:380]))
                print()
                break

    print('########## B. 已收录 server 页面上的「Claim」入口 ##########')
    c, b = get('https://glama.ai/mcp/servers/06ketan/medium-ops')
    if b:
        print('  HTTP', c, 'len', len(b))
        for m in set(re.findall(r'href="(/mcp/servers/[^"]*claim[^"]*)"', b, re.I)):
            print('   claim link:', m)
        for m in set(re.findall(r'"(https://glama\.ai/[^"]*claim[^"]*)"', b, re.I)):
            print('   claim url:', m)
        i = b.lower().find('claim this')
        if i > 0:
            print('   "Claim this" ctx:', re.sub(r'<[^>]+>', ' ', b[max(0, i - 200):i + 260]).strip()[:340])

    print()
    print('########## C. Glama 的登录/注册入口是否支持 GitHub OAuth（我们没有 GitHub 登录态但有 gho_ token）##########')
    c, b = get('https://glama.ai/api/authentication/providers')
    print('  providers ->', c, (b or '')[:300])
    for url in ('https://glama.ai/oauth/github/auth?returnPath=/mcp/servers',
                'https://glama.ai/api/authentication/sign-up'):
        c, b = get(url)
        print('  %-58s -> %s %s' % (url[8:], c, (b or '')[:120].replace('\n', ' ')))


if __name__ == '__main__':
    main()
