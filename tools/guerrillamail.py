# -*- coding: utf-8 -*-
"""guerrillamail：取地址、读收件箱、解析验证码。

mail.tm 的域名池已空（totalItems=0），guerrillamail 仍可用（但响应偶尔非 JSON，
可能是限流，需重试 + 换参数）。
"""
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
BASE = 'https://api.guerrillamail.com/ajax.php?f='
CRED = r'C:\Users\35282\.dsh\bot\workspace\dh_win\studio\_guerrillamail.json'


def call(params, tries=4):
    url = BASE + urllib.parse.urlencode(params)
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
                    last = txt[:200]
                    continue
            except urllib.error.HTTPError as e:
                last = ('HTTP %s ' % e.code) + e.read().decode('utf-8', 'ignore')[:160]
            except Exception as e:
                last = str(e)[:160]
        time.sleep(2 + i * 2)
    return None, last


def get_addr():
    c, d = call({'f': 'get_email_address', 'lang': 'en'})
    if not isinstance(d, dict) or not d.get('email_addr'):
        return None
    with io.open(CRED, 'w', encoding='utf-8') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=1))
    return d


def check_inbox(sid_token):
    c, d = call({'f': 'check_email', 'seq': '0', 'sid_token': sid_token})
    if not isinstance(d, dict):
        return []
    out = []
    for m in (d.get('list') or []):
        out.append({'id': m.get('mail_id'), 'from': m.get('from'),
                    'subject': m.get('subject'), 'date': m.get('mail_date')})
    return out


def fetch_email(sid_token, email_id):
    c, d = call({'f': 'fetch_email', 'email_id': email_id, 'sid_token': sid_token})
    if isinstance(d, dict):
        return d.get('mail_body') or ''
    return ''


if __name__ == '__main__':
    if os.path.exists(CRED):
        with io.open(CRED, encoding='utf-8') as f:
            d = json.load(f)
        print('已有邮箱:', d.get('email_addr'))
    else:
        d = get_addr()
        print('新邮箱:', (d or {}).get('email_addr'))
        if not d:
            raise SystemExit(1)
    msgs = check_inbox(d['sid_token'])
    print('收件箱条数:', len(msgs))
    for m in msgs[:8]:
        print('  -', m['from'], '|', (m['subject'] or '')[:70])
        body = fetch_email(d['sid_token'], m['id'])
        if body:
            print('    正文:', body[:300].replace('\n', ' '))
