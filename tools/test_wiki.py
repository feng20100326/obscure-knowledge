# -*- coding: utf-8 -*-
"""验证维基百科/维基文库 API 可用性与批量速度"""
import urllib.request as u
import urllib.parse as up
import json
import time
import ssl

CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
OPENER = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))
UA = {'User-Agent': 'BiasKnowledgeBot/1.0 (educational static site; contact: 2194421821@qq.com)'}


def api(host, path, params):
    url = f'https://{host}/w/api.php?' + up.urlencode(params)
    req = u.Request(url, headers=UA)
    return json.loads(OPENER.open(req, timeout=20).read().decode())


print('=== 1) 中文维基百科 random 抽取（带extract+categories）===')
t0 = time.time()
try:
    d = api('zh.wikipedia.org', 'w/api.php' if False else '/w/api.php', {
        'action': 'query', 'format': 'json', 'generator': 'random',
        'grnnamespace': '0', 'grnlimit': '10', 'prop': 'extracts|info|categories',
        'exintro': '1', 'explaintext': '1', 'inprop': 'url',
        'cllimit': 'max', 'formatversion': '2',
    })
    pages = d.get('query', {}).get('pages', [])
    print(f'  抽到 {len(pages)} 条，耗时 {time.time()-t0:.1f}s')
    for p in pages[:3]:
        print(f"   - {p.get('title')}: {(p.get('extract') or '')[:70]}...")
        print(f"     分类: {[c['title'] for c in p.get('categories',[])][:4]}")
except Exception as e:
    print('  FAIL', type(e).__name__, str(e)[:120])

print('\n=== 2) 冷门分类定向拉取（按分类取冷门条目）===')
for cat in ('分类:冷门知识', '分类:中国古代史', '分类:生物学', '分类:中医药'):
    try:
        d = api('zh.wikipedia.org', '/w/api.php', {
            'action': 'query', 'format': 'json', 'list': 'categorymembers',
            'cmtitle': cat, 'cmlimit': '8', 'cmnamespace': '0',
        })
        items = d.get('query', {}).get('categorymembers', [])
        print(f'  {cat}: {len(items)} 条 -> {[i["title"] for i in items[:4]]}')
    except Exception as e:
        print(f'  {cat}: FAIL {type(e).__name__}')

print('\n=== 3) 维基文库（公有领域古籍原文）===')
try:
    d = api('zh.wikisource.org', '/w/api.php', {
        'action': 'query', 'format': 'json', 'generator': 'random',
        'grnnamespace': '0', 'grnlimit': '5', 'prop': 'extracts|info',
        'exintro': '1', 'explaintext': '1', 'formatversion': '2',
    })
    ps = d.get('query', {}).get('pages', [])
    print(f'  抽到 {len(ps)} 条')
    for p in ps[:3]:
        print(f"   - {p.get('title')}: {(p.get('extract') or '')[:60]}...")
except Exception as e:
    print('  FAIL', type(e).__name__, str(e)[:100])

print('\n=== 4) 批量吞吐测试（50条耗时）===')
t0 = time.time()
try:
    d = api('zh.wikipedia.org', '/w/api.php', {
        'action': 'query', 'format': 'json', 'generator': 'random',
        'grnnamespace': '0', 'grnlimit': '50', 'prop': 'extracts|info',
        'exintro': '1', 'explaintext': '1', 'formatversion': '2',
    })
    n = len(d.get('query', {}).get('pages', []))
    print(f'  50条耗时 {time.time()-t0:.1f}s -> 推算1000条约 {(time.time()-t0)*20:.0f}s')
except Exception as e:
    print('  FAIL', type(e).__name__)
