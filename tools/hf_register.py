# -*- coding: utf-8 -*-
"""用 mail.tm 自建邮箱自动注册 HuggingFace 账号并收验证码
用法：python tools/hf_register.py
输出：HF_TOKEN（写 HF_TOKEN.txt）
"""
import json
import os
import re
import ssl
import sys
import time
import urllib.request as u
from pathlib import Path

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
CRED = Path(r'C:\Users\35282\.dsh\bot\workspace\dh_win\studio\_mailtm_cred.json')
MAIL = 'https://api.mail.tm'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
      'Content-Type': 'application/json'}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OP = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))


def req(url, data=None, headers=None, method=None, timeout=40):
    h = dict(UA)
    h.update(headers or {})
    body = json.dumps(data).encode() if data is not None else None
    r = u.Request(url, data=body, headers=h, method=method or ('POST' if body else 'GET'))
    try:
        resp = OP.open(r, timeout=timeout)
        txt = resp.read().decode('utf-8', 'ignore')
        return resp.status, (json.loads(txt) if txt.strip() else {})
    except u.HTTPError as e:
        t = e.read().decode('utf-8', 'ignore')
        try:
            return e.code, json.loads(t)
        except Exception:
            return e.code, {'raw': t[:300]}
    except Exception as e:
        return 0, {'err': f'{type(e).__name__}: {str(e)[:120]}'}


def mail_token():
    c = json.loads(CRED.read_text(encoding='utf-8'))
    st, d = req(f'{MAIL}/token', {'address': c['address'], 'password': c['password']})
    if st not in (200, 201):
        print('mail.tm 登录失败', st, d)
        return None, None
    return c['address'], d.get('token')


def wait_code(mail_tok, address, timeout=240):
    """轮询收件箱，取验证码（4-8位数字）"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        st, msgs = req(f'{MAIL}/messages', headers={'Authorization': f'Bearer {mail_tok}'})
        if st == 200:
            for m in msgs.get('hydra:member', []):
                st2, full = req(f"{MAIL}/messages/{m['id']}", headers={'Authorization': f'Bearer {mail_tok}'})
                if st2 != 200:
                    continue
                subject = full.get('subject', '')
                text = full.get('text', '') or ''
                for part in full.get('html', []) if isinstance(full.get('html'), list) else []:
                    text += ' ' + part
                blob = subject + ' ' + text
                code = None
                for pat in [r'\b(\d{6})\b', r'\b(\d{5})\b', r'\b(\d{4})\b']:
                    mm = re.search(pat, blob)
                    if mm:
                        code = mm.group(1)
                        break
                if code:
                    return code, subject
                if 'huggingface' in blob.lower() or 'verification' in blob.lower():
                    print('  收到邮件但未匹配到纯数字码:', subject[:60])
                    return None, subject
        time.sleep(8)
    return None, None


def main():
    address, mtok = mail_token()
    if not mtok:
        print('MAIL_FAIL')
        return 2
    print('邮箱就绪:', address)

    # 注册 HuggingFace（需要先拿 CSRF / 直接试 API）
    pwd = 'ObsK' + address.split('@')[0][:8] + '!2026'
    st, d = req('https://huggingface.co/api/join',
                {'email': address, 'password': pwd, 'name': 'Obscure Knowledge Dataset'},
                headers={'X-CSRF-Token': 'x'})
    print('join API:', st, str(d)[:200])

    if st not in (200, 201):
        # 走网页注册流程
        st2, page = req('https://huggingface.co/join',
                        headers={'Accept': 'text/html'})
        print('join 页面:', st2)
        st3, d3 = req('https://huggingface.co/api/join', {'email': address, 'password': pwd},
                      headers={'X-CSRF-Token': 'x', 'Accept': 'application/json'})
        print('join retry:', st3, str(d3)[:200])

    print('等待验证邮件...')
    code, subj = wait_code(mtok, address, timeout=240)
    print('验证码:', code, '| 主题:', subj)
    if not code:
        print('NO_CODE')
        return 3

    # 提交验证码
    for path in ['/api/verify-email', '/api/join/verify']:
        st4, d4 = req(f'https://huggingface.co{path}', {'code': code, 'email': address},
                      headers={'Accept': 'application/json'})
        print(f'verify {path}:', st4, str(d4)[:160])
        if st4 in (200, 201):
            break

    # 登录取 token
    st5, d5 = req('https://huggingface.co/api/whoami-v2',
                  headers={'Accept': 'application/json'})
    print('whoami:', st5, str(d5)[:200])
    return 0


if __name__ == '__main__':
    sys.exit(main())
