# -*- coding: utf-8 -*-
"""发新版本 MCPB：支持命令行指定版本号。"""
import json
import os
import ssl
import subprocess
import sys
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
ASSET = 'obscure-knowledge-mcp.mcpb'


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, method='GET', data=None, raw=None, ctype=None, base='https://api.github.com'):
    body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    if ctype:
        h['Content-Type'] = ctype
    for o in OPENERS:
        try:
            r = o.open(u.Request(base + path, data=body, headers=h, method=method), timeout=180)
            txt = r.read().decode('utf-8', 'ignore')
            try:
                return r.getcode(), json.loads(txt)
            except Exception:
                return r.getcode(), txt
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, {}


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else 'v1.3.0'
    asset_path = os.path.join(ROOT, 'dist', ASSET)
    if not os.path.exists(asset_path):
        print('ASSET MISSING: run build_mcpb.py first')
        return
    tok = gh_token()

    c, rel = api('/repos/%s/releases/tags/%s' % (REPO, tag), tok)
    print('existing release:', c)
    if c != 200:
        body = {
            "tag_name": tag,
            "name": "%s — 偏门知识志 MCPB 包" % tag,
            "body": (
                "偏门知识志 MCP 服务器 %s。\n\n"
                "- MCPB 包（Node stdio）：`%s`\n"
                "- 三个工具：search_knowledge / get_entry / list_categories\n"
                "- 库容量与分类数以 server.json description 为准（随内容库每日更新）\n"
                "- 站点：https://feng20100326.github.io/obscure-knowledge/\n\n"
                "安装：解包后以 `node server.mjs` 启动（需 Node.js 18+）。"
            ),
            "draft": False,
            "prerelease": False,
        }
        c, rel = api('/repos/%s/releases' % REPO, tok, method='POST', data=body)
        print('create release:', c)
        if c not in (200, 201):
            print(str(rel)[:500])
            return
    print('release id:', rel.get('id'), 'url:', rel.get('html_url'))

    with open(asset_path, 'rb') as f:
        data = f.read()
    c, out = api('/repos/%s/releases/%s/assets?name=%s' % (REPO, rel['id'], ASSET), tok,
                 method='POST', raw=data, ctype='application/octet-stream',
                 base='https://uploads.github.com')
    print('upload asset:', c)
    if c in (200, 201):
        print('asset url:', out.get('browser_download_url'))
    else:
        print(str(out)[:400])

    c, rel2 = api('/repos/%s/releases/tags/%s' % (REPO, tag), tok)
    for a in rel2.get('assets', []):
        print('ASSET:', a['name'], a['size'], a['browser_download_url'])


if __name__ == '__main__':
    main()
