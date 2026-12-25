# -*- coding: utf-8 -*-
"""用浏览器会话的 FCCDCF cookie 取 guerrillamail 收件箱（找出 Glama 的 OTP）。"""
import json
import ssl
import urllib.parse
import urllib.request as u
import urllib.error
from urllib.parse import unquote

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'

# 从浏览器复制来的 FCCDCF（值未 URL 编码部分已解码）
FCCDCF_RAW = ("[[null,null,null,null],[null,null,null,null],[[\"\",\"c87193b6-513e-4cb7-947b-88f27a38bed8\"],"
               "[1798179116,73000000]],[[\"\",\"sIpTtJ\"],\"\",[1798179116,72000000]]]")


def get(url, cookie=None):
    h = {'User-Agent': UA, 'Accept': 'application/json,*/*',
         'Referer': 'https://www.guerrillamail.com/'}
    if cookie:
        h['Cookie'] = cookie
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers=h), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    # 直接用已知的邮箱 + 让 API 返回该邮箱的 sid：先 get_email_address 拿到同域地址不保证同一会话
    # 改用 check_email 带 sid（从 FCCDCF 解出的 sid）
    import re
    m = re.search(r'\[\[\["","([a-z0-9]{8,})"\]', FCCDCF_RAW)
    sid = m.group(1) if m else ''
    print('从 FCCDCF 解出的 sid:', sid or '(无)')

    # 同时试：直接查该邮箱（用 API 的 check_email 不带 sid 也许能按地址查）
    cookie = 'FCCDCF=' + urllib.parse.quote(FCCDCF_RAW, safe='')
    c, b = get('https://api.guerrillamail.com/ajax.php?f=check_email&seq=0&sid_token=' + sid, cookie)
    print('check_email ->', c)
    try:
        j = json.loads(b)
        lst = j.get('list') or []
        print('  收件箱 %d 条' % len(lst))
        for m2 in lst[:8]:
            print('   -', m2.get('mail_from'), '|', (m2.get('mail_subject') or '')[:60])
        for m2 in lst:
            if 'glama' in (m2.get('mail_from') or '').lower() or 'glama' in (m2.get('mail_subject') or '').lower():
                print('  >>> GLAMA MAIL id=', m2.get('mail_id'))
                c2, b2 = get('https://api.guerrillamail.com/ajax.php?f=fetch_email&email_id=%s&sid_token=%s'
                             % (m2.get('mail_id'), sid), cookie)
                try:
                    body = json.loads(b2).get('mail_body') or ''
                    print(body[:1500])
                except Exception as e:
                    print('  fetch err', e, (b2 or '')[:200])
    except Exception as e:
        print('  parse err', e, (b or '')[:200])


if __name__ == '__main__':
    main()
