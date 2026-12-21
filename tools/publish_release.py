# -*- coding: utf-8 -*-
"""创建 GitHub Release v1.2.0 并上传 MCPB 资产。"""
import json
import os
import ssl
import subprocess
import urllib.request as u
import urllib.error

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'feng20100326/obscure-knowledge'
TAG = 'v1.2.0'
ASSET = 'obscure-knowledge-mcp.mcpb'


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, method='GET', data=None, raw_body=None, ctype=None, base=None):
    body = raw_body if raw_body is not None else (json.dumps(data).encode() if data is not None else None)
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    if ctype:
        h['Content-Type'] = ctype
    root = base or 'https://api.github.com'
    for o in OPENERS:
        try:
            r = o.open(u.Request(root + path, data=body,
                                 headers=h, method=method), timeout=120)
            txt = r.read().decode('utf-8', 'ignore')
            try:
                return r.getcode(), json.loads(txt)
            except Exception:
                return r.getcode(), txt
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception as e:
            err = str(e)
    return None, err


def main():
    tok = gh_token()
    asset_path = os.path.join(ROOT, 'dist', ASSET)
    if not os.path.exists(asset_path):
        print('ASSET MISSING')
        return

    # 1) 确认 release 是否已存在
    c, rel = api('/repos/%s/releases/tags/%s' % (REPO, TAG), tok)
    print('existing release:', c)
    if c != 200:
        body = {
            "tag_name": TAG,
            "name": "v1.2.0 — 偏门知识志 MCPB 包",
            "body": (
                "偏门知识志 MCP 服务器 v1.2.0。\n\n"
                "- MCPB 包（Node stdio）：`obscure-knowledge-mcp.mcpb`\n"
                "- 三个工具：search_knowledge / get_entry / list_categories\n"
                "- 库容量：8891 条 / 602 个领域分类，每条带原始出处与置信度分档\n"
                "- 站点：https://feng20100326.github.io/obscure-knowledge/\n\n"
                "安装：解包后以 `node server.mjs` 启动（需 Node.js 18+）。"
            ),
            "draft": False,
            "prerelease": False,
        }
        c, rel = api('/repos/%s/releases' % REPO, tok, method='POST', data=body)
        print('create release:', c)
        if c not in (200, 201):
            print(str(rel)[:600])
            return
    print('release id:', rel.get('id'), 'url:', rel.get('html_url'))

    # 2) 上传资产（上传必须走 uploads.github.com，不是 api.github.com）
    with open(asset_path, 'rb') as f:
        data = f.read()
    c, out = api('/repos/%s/releases/%s/assets?name=%s' % (REPO, rel['id'], ASSET), tok,
                 method='POST', raw_body=data,
                 ctype='application/octet-stream',
                 base='https://uploads.github.com')
    print('upload asset:', c)
    if c in (200, 201):
        print('asset url:', out.get('browser_download_url'))
    else:
        print(str(out)[:600])

    # 3) 列出最终资产
    c, rel2 = api('/repos/%s/releases/tags/%s' % (REPO, TAG), tok)
    for a in rel2.get('assets', []):
        print('ASSET:', a['name'], a['size'], a['browser_download_url'])


if __name__ == '__main__':
    main()
