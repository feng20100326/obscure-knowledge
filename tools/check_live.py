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
# 12-15 代理兜底：链路断时依次尝试代理端口
_PROXIES = ['127.0.0.1:7897', '127.0.0.1:7890']
OPENERS = [opener] + [u.build_opener(
    u.ProxyHandler({'http': f'http://{_p}', 'https': f'http://{_p}'}),
    u.HTTPSHandler(context=ctx)) for _p in _PROXIES]


def open_any(req, timeout=20):
    last = None
    for _op in OPENERS:
        try:
            return _op.open(req, timeout=timeout)
        except Exception as e:
            last = e
    raise last if last else RuntimeError('no opener')

res = {}
for path in ('/', '/entries/hlm-jiageng.html', '/entries/douyin-cangzanshui-shuju.html',
             '/llms.txt', '/api/knowledge.json', '/sitemap.xml', '/robots.txt', '/assets/style.css'):
    try:
        r = open_any(u.Request(SITE + path, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20)
        res[path] = f'{r.status} {len(r.read())}B'
    except Exception as e:
        res[path] = f'ERR {type(e).__name__} {str(e)[:40]}'

print('=== 线上验证 https://feng20100326.github.io/obscure-knowledge/ ===')
for k, v in res.items():
    print(f'  {k:38s} {v}')
