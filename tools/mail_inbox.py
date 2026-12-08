# -*- coding: utf-8 -*-
"""测试 QQ 邮箱 IMAP 收信（用同一授权码），供自动注册取验证码"""
import imaplib
import os
import email
from email.header import decode_header

AUTH = os.environ.get('DY_MAIL_AUTH') or 'sjmxwcioxqpvdica'
USER = '2194421821@qq.com'


def read_last(limit=3, unread_only=False):
    M = imaplib.IMAP4_SSL('imap.qq.com', 993)
    M.login(USER, AUTH)
    M.select('INBOX')
    typ, data = M.search(None, 'ALL')
    ids = data[0].split()
    ids = ids[-limit:]
    out = []
    for i in ids:
        typ, d = M.fetch(i, '(RFC822)')
        if not d or not d[0]:
            continue
        msg = email.message_from_bytes(d[0][1])
        subj = ''
        for k, v in decode_header(msg.get('Subject', '')):
            subj += v if isinstance(v, str) else (v.decode('utf-8', 'ignore') if isinstance(v, bytes) else '')
        body = ''
        if msg.is_multipart():
            for part in msg.walk():
                ct = part.get_content_type()
                if ct == 'text/plain' and 'attachment' not in str(part.get('Content-Disposition', '')):
                    body = part.get_payload(decode=True).decode('utf-8', 'ignore')
                    break
        else:
            body = msg.get_payload(decode=True).decode('utf-8', 'ignore') if msg.get_payload(decode=True) else ''
        out.append({'from': msg.get('From', ''), 'subject': subj,
                    'date': msg.get('Date', ''), 'body': body[:800]})
    M.close(); M.logout()
    return out


if __name__ == '__main__':
    try:
        mails = read_last(3)
        print(f'IMAP 可用，读到 {len(mails)} 封:')
        for m in mails:
            print(f"  [{m['date']}] {m['subject'][:60]}")
            print(f"    {m['body'][:150].strip()}")
    except Exception as e:
        print('IMAP FAIL:', type(e).__name__, str(e)[:150])
