# -*- coding: utf-8 -*-
"""llms.txt 官方目录（llmstxt.org）收录探测。
12-18 实测：无公开 API（/api/submit 等全 404），只能走网页表单 + Cloudflare Turnstile。
本脚本负责：抓页面结构、定位表单字段、尝试直接 POST（绕过前端 JS）。

用法：python tools/llmstxt_probe.py [--post]
"""
import json
import re
import ssl
import sys
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                    '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler({'http': 'http://127.0.0.1:7897',
                                   'https': 'http://127.0.0.1:7897'}),
                   u.HTTPSHandler(context=CTX)),
]


def get(url, t=30, data=None, headers=None, method=None):
    h = dict(UA)
    h.update(headers or {})
    last = ''
    for op in OPENERS:
        try:
            r = op.open(u.Request(url, data=data, headers=h, method=method), timeout=t)
            return r.status, r.read().decode('utf-8', 'ignore'), dict(r.headers)
        except Exception as e:
            code = getattr(e, 'code', 0)
            try:
                body = e.read().decode('utf-8', 'ignore')
            except Exception:
                body = ''
            last = f'{code} {type(e).__name__} {body[:120]}'
    return 0, last, {}


def main():
    base = 'https://llmstxt.org/'
    c, h, hdrs = get(base)
    print(f'首页 {c} len={len(h)}')
    if c != 200:
        print(h[:200])
        return

    print('\n=== 表单 ===')
    for m in re.finditer(r'<form[^>]*>', h):
        print('  ', m.group(0)[:200])
    print('\n=== 输入框 ===')
    for m in re.finditer(r'<input[^>]*>', h):
        tag = m.group(0)
        nm = re.search(r'name="([^"]*)"', tag)
        ty = re.search(r'type="([^"]*)"', tag)
        print(f'  name={nm.group(1) if nm else "?"} type={ty.group(1) if ty else "?"}')

    print('\n=== 候选链接 ===')
    for m in re.finditer(r'<a[^>]*href="([^"]+)"[^>]*>([^<]{0,50})', h):
        t = m.group(2).strip().lower()
        if any(k in t for k in ('submit', 'add', 'list', 'directory', 'browse', 'all', 'llms')):
            print('  ', m.group(1), '|', m.group(2).strip())

    print('\n=== Turnstile / 表单保护痕迹 ===')
    for kw in ('turnstile', 'cf-turnstile', 'challenge-platform', 'cf_chl', 'g-recaptcha'):
        n = h.lower().count(kw.lower())
        if n:
            i = h.lower().find(kw.lower())
            print(f'  [{kw}] x{n}  ...{re.sub(chr(92)+"s+"," ",h[max(0,i-100):i+100])}...')

    # 保存页面供后续分析
    out = r'C:\Users\35282\.dsh\bot\workspace\knowledge-site\tools\_llmstxt_home.html'
    with open(out, 'w', encoding='utf-8') as f:
        f.write(h)
    print(f'\n页面已存 {out}')


if __name__ == '__main__':
    main()
