# -*- coding: utf-8 -*-
"""申请一个新的 mail.tm 邮箱（旧号已 404 失效），用于注册 Glama 账号。

mail.tm 公共 API：注册账号需要（address, password）。
"""
import io
import json
import os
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
ROOT = r'C:\Users\35282\.dsh\bot\workspace\dh_win\studio'
CRED = os.path.join(ROOT, '_mailtm_cred.json')
PASSWORD = 'Gl4ma!Ok2026#9x'


def call(url, data=None, method='GET', token=None):
    h = {'User-Agent': 'dsh', 'Content-Type': 'application/json', 'Accept': 'application/json'}
    if token:
        h['Authorization'] = 'Bearer ' + token
    body = json.dumps(data).encode() if data is not None else None
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, data=body, headers=h, method=method), timeout=60)
            txt = r.read().decode('utf-8', 'ignore')
            try:
                return r.getcode(), json.loads(txt)
            except Exception:
                return r.getcode(), txt
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, {}


def main():
    # 1) 列出可用域名
    c, d = call('https://api.mail.tm/domains')
    if c != 200:
        print('domains HTTP', c, str(d)[:200])
        return
    if isinstance(d, list):
        members = d
    else:
        members = d.get('hydra:member') or d.get('member') or []
    domains = [x['domain'] for x in members if isinstance(x, dict) and x.get('domain')]
    print('可用域名:', domains[:6])
    if not domains:
        print('无可用域名')
        return
    domain = domains[0]

    # 2) 注册
    addr = 'glama-ok-2026@' + domain
    c, d = call('https://api.mail.tm/accounts', {
        'address': addr, 'password': PASSWORD}, 'POST')
    print('注册 HTTP', c)
    if c not in (200, 201):
        print('  ', str(d)[:300])
        # 换域名重试
        for dm in domains[1:4]:
            addr = 'glama-ok-2026@' + dm
            c, d = call('https://api.mail.tm/accounts', {
                'address': addr, 'password': PASSWORD}, 'POST')
            print('  重试 %s -> %s' % (dm, c))
            if c in (200, 201):
                break
    if c not in (200, 201):
        print('注册失败')
        return
    token = d.get('token')
    print('  地址:', d.get('address'), '| token 长度', len(token or ''))

    with io.open(CRED, 'w', encoding='utf-8') as f:
        f.write(json.dumps({'address': d.get('address'), 'password': PASSWORD,
                            'token': token}, ensure_ascii=False, indent=1))
    print('  凭据已写入', CRED)

    # 3) 验证
    c, v = call('https://api.mail.tm/me', token=token)
    print('  验证 HTTP', c, (v or {}).get('address') if isinstance(v, dict) else '')


if __name__ == '__main__':
    main()
