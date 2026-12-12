# -*- coding: utf-8 -*-
"""线上站点验证（修正 ssl 用法）"""
import urllib.request as u
import ssl
import json

SITE = 'https://feng20100326.github.io/obscure-knowledge'
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
opener = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=ctx))

res = {}
for path in ('/', '/entries/hlm-jiageng.html', '/entries/douyin-cangzanshui-shuju.html',
             '/llms.txt', '/api/knowledge.json', '/sitemap.xml', '/robots.txt', '/assets/style.css'):
    try:
        r = opener.open(u.Request(SITE + path, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20)
        res[path] = f'{r.status} {len(r.read())}B'
    except Exception as e:
        res[path] = f'ERR {type(e).__name__} {str(e)[:40]}'

print('=== 线上验证 https://feng20100326.github.io/obscure-knowledge/ ===')
for k, v in res.items():
    print(f'  {k:38s} {v}')
