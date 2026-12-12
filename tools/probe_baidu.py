# -*- coding: utf-8 -*-
"""探路：百度站长平台注册/登录/提交接口可达性"""
import urllib.request as u
import urllib.parse as up
import ssl
import json

CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
OPENER = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}


def get(url, timeout=20):
    try:
        r = OPENER.open(u.Request(url, headers=UA), timeout=timeout)
        return r.status, r.read().decode('utf-8', 'ignore')
    except Exception as e:
        return 0, f'{type(e).__name__}: {str(e)[:100]}'


for url in (
    'https://ziyuan.baidu.com/regsiter',
    'https://ziyuan.baidu.com/',
    'https://ziyuan.baidu.com/linksubmit/url',
    'https://ziyuan.baidu.com/linksubmit/index',
    'https://data.zz.baidu.com/urls?site=https://feng20100326.github.io/obscure-knowledge&token=test',
):
    code, body = get(url)
    print(f'{code} {url}')
    if code == 200:
        print('    片段:', ' '.join(body[:220].split())[:180])
    elif code:
        print('    ', body[:100])
