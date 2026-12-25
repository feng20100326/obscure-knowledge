# -*- coding: utf-8 -*-
"""获取并保存 guerrillamail 临时邮箱凭据。"""
import io
import json
import os
import ssl
import time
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
CRED = r'C:\Users\35282\.dsh\bot\workspace\dh_win\studio\_guerrillamail.json'


def call(params, tries=5):
    url = 'https://api.guerrillamail.com/ajax.php?f=' + urllib.parse.urlencode(params)
    last = ''
    for i in range(tries):
        for o in OPENERS:
            try:
                r = o.open(u.Request(url, headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                                  '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
                    'Accept': 'application/json,text/javascript,*/*',
                    'Referer': 'https://www.guerrillamail.com/'}), timeout=60)
                txt = r.read().decode('utf-8', 'ignore')
                try:
                    return r.getcode(), json.loads(txt)
                except Exception:
                    last = txt[:160]
                    continue
            except urllib.error.HTTPError as e:
                last = 'HTTP %s %s' % (e.code, e.read().decode('utf-8', 'ignore')[:120])
            except Exception as e:
                last = str(e)[:160]
        time.sleep(2 + i * 2)
    return None, last


def main():
    c, d = call({'f': 'get_email_address', 'lang': 'en'})
    if not isinstance(d, dict) or not d.get('email_addr'):
        print('获取失败:', str(d)[:200])
        return
    with io.open(CRED, 'w', encoding='utf-8') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=1))
    print('EMAIL=' + d['email_addr'])
    print('SID=' + d['sid_token'])
    print('已保存', CRED)


if __name__ == '__main__':
    main()
