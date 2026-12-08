# -*- coding: utf-8 -*-
"""创建 GitHub 仓库并开启 Pages（用 GCM 已有凭据，不打印明文）"""
import subprocess
import urllib.request as u
import json
import os
import sys
import time

REPO = 'obscure-knowledge'
OWNER = 'feng20100326'
UA = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/vnd.github+json',
      'Authorization': None, 'Content-Type': 'application/json'}


def get_token():
    p = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True, encoding='utf-8', errors='ignore')
    for line in p.stdout.splitlines():
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return None


tok = get_token()
if not tok:
    print('NO_TOKEN'); sys.exit(1)
H = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/vnd.github+json',
     'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'}


def api(method, path, data=None):
    body = json.dumps(data).encode() if data is not None else None
    req = u.Request('https://api.github.com' + path, data=body, headers=H, method=method)
    try:
        r = u.urlopen(req, timeout=25)
        return r.status, json.loads(r.read().decode('utf-8', 'ignore') or '{}')
    except u.HTTPError as e:
        return e.code, json.loads(e.read().decode('utf-8', 'ignore') or '{}')
    except Exception as e:
        return 0, {'error': f'{type(e).__name__}: {str(e)[:80]}'}


# 1) 建仓库
code, d = api('POST', f'/user/repos', {
    'name': REPO, 'description': '可溯源的冷门知识库 · 为 AI 引用与搜索引擎收录而写',
    'homepage': 'https://feng20100326.github.io/obscure-knowledge/',
    'public': True, 'has_issues': True, 'has_wiki': False,
})
print('CREATE_REPO:', code, d.get('full_name') or d.get('message'))
if code == 422 and 'already exists' in str(d.get('message', '')):
    print('仓库已存在，继续')
elif code not in (200, 201):
    print('建仓失败:', json.dumps(d, ensure_ascii=False)[:300]); sys.exit(1)

# 2) 开 Pages（source=main, root=/static）
time.sleep(1)
code, d = api('POST', f'/repos/{OWNER}/{REPO}/pages', {'source': {'branch': 'main', 'path': '/static'}})
print('ENABLE_PAGES:', code, json.dumps(d, ensure_ascii=False)[:200])
if code == 409:
    print('Pages 已开启')
elif code not in (200, 201):
    # 兜底：可能需要先有默认分支内容
    print('Pages 设置返回:', code, d.get('message'))

# 3) 校验
code, d = api('GET', f'/repos/{OWNER}/{REPO}/pages')
print('PAGES_STATUS:', code, json.dumps(d, ensure_ascii=False)[:200])
