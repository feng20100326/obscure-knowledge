# -*- coding: utf-8 -*-
"""等待部署 → IndexNow 推送 → 线上抽样验证"""
import subprocess
import sys
import time
import urllib.request as u
import ssl
import json
from pathlib import Path

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
SITE = 'https://feng20100326.github.io/obscure-knowledge'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
OPENER = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))
PY = r'C:\Users\35282\AppData\Local\Programs\Python\Python312\python.exe'


def token():
    p = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True, encoding='utf-8', errors='ignore')
    for l in p.stdout.splitlines():
        if l.startswith('password='):
            return l.split('=', 1)[1].strip()


H = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/vnd.github+json',
     'Authorization': 'Bearer ' + token()}

# 1) 等待 workflow 完成
for i in range(20):
    try:
        r = json.loads(u.urlopen(u.Request(
            'https://api.github.com/repos/feng20100326/obscure-knowledge/actions/runs?per_page=1',
            headers=H), timeout=20).read().decode())
        runs = r.get('workflow_runs', [])
        if runs and runs[0]['status'] == 'completed':
            print(f"build: {runs[0]['conclusion']} ({runs[0]['run_started_at']})")
            break
    except Exception as e:
        print('api err', type(e).__name__)
    time.sleep(15)

time.sleep(10)

# 2) IndexNow 推送
p = subprocess.run([PY, str(ROOT / 'tools' / 'indexnow.py')], capture_output=True,
                   text=True, encoding='utf-8', errors='ignore')
print('\n' + (p.stdout or p.stderr)[:800])

# 3) 线上验证
print('=== 线上验证 ===')
checks = ['/', '/llms.txt', '/api/knowledge.json', '/api/knowledge-0.json',
          '/sitemap.xml', '/by-cat/' + '%E5%8F%A4%E4%BB%A3%E7%BB%8F%E6%B5%8E.html']
for path in checks:
    try:
        r = OPENER.open(u.Request(SITE + path, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20)
        print(f'  {path[:46]:46s} {r.status} {len(r.read())}B')
    except Exception as e:
        print(f'  {path[:46]:46s} ERR {type(e).__name__}')

# 4) 抽一个条目页看内容
try:
    data = json.loads(OPENER.open(u.Request(SITE + '/api/knowledge.json', headers={'User-Agent': 'M'}), timeout=20).read().decode())
    print(f"\n线上条目总数: {data.get('total')}")
    e = data['entries'][5]
    r = OPENER.open(u.Request(SITE + '/entries/' + e['id'] + '.html', headers={'User-Agent': 'M'}), timeout=20)
    h = r.read().decode('utf-8', 'ignore')
    print(f"抽样条目: {e['title'][:50]}")
    print(f"  页面 {r.status}, {len(h)}B, 含JSON-LD: {h.count('application/ld+json')}, 含FAQ: {'常见问答' in h}")
except Exception as ex:
    print('sample err', type(ex).__name__, ex)
