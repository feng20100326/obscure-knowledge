# -*- coding: utf-8 -*-
"""排查 mail.tm 域名列表为空的原因，并试备选临时邮箱服务。"""
import json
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


def get(url, accept='application/json,*/*'):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': 'dsh', 'Accept': accept}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception as e:
            err = str(e)
    return None, err


def main():
    print('########## A. mail.tm 域名接口原始返回 ##########')
    c, b = get('https://api.mail.tm/domains')
    print('  HTTP', c, 'len', len(b) if b else 0)
    print('  原始:', (b or '')[:400])
    try:
        j = json.loads(b)
        print('  解析:', json.dumps(j, ensure_ascii=False)[:400])
    except Exception:
        pass

    print()
    print('########## B. mail.tm 其它端点 ##########')
    for u2 in ('https://api.mail.tm/domains?page=1',
               'https://api.mail.tm/domains/1',
               'https://api.mail.tm/'):
        c2, b2 = get(u2)
        print('  %-44s -> %s %s' % (u2[8:], c2, (b2 or '')[:140].replace('\n', ' ')))

    print()
    print('########## C. 备选临时邮箱服务 ##########')
    # 1seemail / guerrillamail / mail.gw 等公开 API
    alts = [
        ('https://api.mail.gw/domains', 'mail.gw (同 mail.tm 后端)'),
        ('https://api.guerrillamail.com/ajax.php?f=get_email_address', 'guerrillamail'),
    ]
    for url, name in alts:
        c3, b3 = get(url)
        print('  %-22s %-46s -> %s %s' % (name, url[8:54], c3, (b3 or '')[:180].replace('\n', ' ')))


if __name__ == '__main__':
    main()
