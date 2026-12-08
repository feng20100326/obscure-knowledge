# -*- coding: utf-8 -*-
"""等待 Pages 构建完成并验证线上可用"""
import subprocess
import urllib.request as u
import json
import time
import ssl

CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
SITE = 'https://feng20100326.github.io/obscure-knowledge'


def token():
    p = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True, encoding='utf-8', errors='ignore')
    for l in p.stdout.splitlines():
        if l.startswith('password='):
            return l.split('=', 1)[1].strip()


H = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/vnd.github+json',
     'Authorization': 'Bearer ' + token()}


def api(path):
    return json.loads(u.urlopen(u.Request('https://api.github.com' + path, headers=H), timeout=20).read().decode())


def check_site():
    res = {}
    for path in ('/', '/entries/hlm-jiageng.html', '/llms.txt', '/api/knowledge.json', '/sitemap.xml'):
        try:
            r = u.urlopen(u.Request(SITE + path, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15), context=CTX)
            res[path] = f'{r.status} {len(r.read())}B'
        except Exception as e:
            res[path] = f'ERR {type(e).__name__}'
    return res


for i in range(15):
    r = api('/repos/feng20100326/obscure-knowledge/actions/runs?per_page=3')
    runs = r.get('workflow_runs', [])
    if runs:
        for run in runs[:2]:
            print(f"run: {run['name']:26s} status={run['status']:11s} conclusion={run['conclusion']}")
        if runs[0]['status'] == 'completed':
            break
    else:
        print('(暂无 run)')
    time.sleep(20)

pg = api('/repos/feng20100326/obscure-knowledge/pages')
print('\nPAGES:', json.dumps(pg, ensure_ascii=False)[:260])
print('\n=== 线上验证 ===')
for k, v in check_site().items():
    print(f'  {k:34s} {v}')
