# -*- coding: utf-8 -*-
"""验证 IndexNow 生效情况 + 收录现状查询"""
import urllib.request as u
import urllib.parse as up
import ssl
import re
import json

CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
OPENER = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}
SITE = 'https://feng20100326.github.io/obscure-knowledge'

print('=== 1) Bing 收录现状（site: 查询）===')
for q in ('site:feng20100326.github.io/obscure-knowledge', 'site:feng20100326.github.io'):
    try:
        url = 'https://www.bing.com/search?q=' + up.quote(q) + '&count=30'
        h = OPENER.open(u.Request(url, headers=UA), timeout=25).read().decode('utf-8', 'ignore')
        cnt = re.search(r'<span class="sb_count">([^<]+)</span>', h)
        hits = sorted(set(re.findall(r'https://feng20100326\.github\.io/obscure-knowledge[^"&<>]*', h)))
        print(f'  查询「{q}」')
        print(f'    结果计数: {cnt.group(1) if cnt else "未取到"}   命中页: {len(hits)}')
        for x in hits[:5]:
            print('     ', x[:100])
    except Exception as e:
        print('  fail', type(e).__name__, str(e)[:60])

print('\n=== 2) 百度收录现状 ===')
try:
    url = 'https://www.baidu.com/s?wd=' + up.quote('site:feng20100326.github.io')
    h = OPENER.open(u.Request(url, headers=UA), timeout=25).read().decode('utf-8', 'ignore')
    m = re.search(r'百度为您找到相关结果约?([\d,]+)', h)
    m2 = re.search(r'相关结果约[\d,]+', h)
    n = len(set(re.findall(r'feng20100326\.github\.io', h)))
    print(f'  提示: {m.group(1) if m else (m2.group(0) if m2 else "未取到")}  页面内提及域名次数: {n}')
except Exception as e:
    print('  fail', type(e).__name__, str(e)[:60])

print('\n=== 3) 百度是否支持 IndexNow（查官方说明）===')
try:
    for url in ('https://www.indexnow.org/documentation',
                'https://www.indexnow.org/faq'):
        h = OPENER.open(u.Request(url, headers=UA), timeout=25).read().decode('utf-8', 'ignore')
        txt = ' '.join(re.sub(r'<[^>]+>', ' ', h).split())
        baidu = 'Baidu' in txt or '百度' in txt
        print(f'  {url}: 提及百度={baidu}')
        for kw in ('Baidu', '百度'):
            i = txt.find(kw)
            if i > -1:
                print('    ', txt[max(0,i-120):i+160])
                break
except Exception as e:
    print('  fail', type(e).__name__, str(e)[:60])
