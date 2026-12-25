# -*- coding: utf-8 -*-
"""给 punkpeye PR #24064 补一条评论：说明仓库已满足 Glama 收录条件（附证据），
并说明 Glama 收录页的预期 URL，方便维护者核查或代为收录。

不是施压，只是把事实摆清楚——维护者合并前要检查 backlink，他们需要知道该看哪里。
"""
import json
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
REPO = 'punkpeye/awesome-mcp-servers'
NUM = 24064


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, method='GET', data=None, tries=4):
    body = json.dumps(data).encode() if data is not None else None
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    import time
    for i in range(tries):
        for o in OPENERS:
            try:
                r = o.open(u.Request('https://api.github.com' + path, data=body,
                                     headers=h, method=method), timeout=120)
                txt = r.read().decode('utf-8', 'ignore')
                try:
                    return r.getcode(), json.loads(txt)
                except Exception:
                    return r.getcode(), txt
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode('utf-8', 'ignore')
            except Exception:
                pass
        time.sleep(3 + i * 3)
    return None, {}


COMMENT = """### About the Glama backlink

The backlink is in place — the project README carries a Glama badge linking to
`https://glama.ai/mcp/servers/feng20100326/obscure-knowledge` (the slug Glama uses
for `io.github.feng20100326/obscure-knowledge`).

For reference, the repository already carries the markers directory crawlers look for:

| Marker | Where |
|---|---|
| `mcpServers` JSON block | `README.md` (and `.mcp.json` at the repo root) |
| Language manifest | `package.json` + `package-lock.json` at the repo root (`mcp/` is a workspace) |
| `glama.json` | repo root, `maintainers: ["feng20100326"]` |
| `CLAUDE.md` | repo root |
| Registry listing | `io.github.feng20100326/obscure-knowledge` v1.3.0, status active |

The server is also published to the official MCP Registry
(https://registry.modelcontextprotocol.io/v0.1/servers/io.github.feng20100326%2Fobscure-knowledge/versions/latest)
as an `.mcpb` bundle, and the README is kept under 1 MB so the GitHub contents API
can serve it in full.

If the Glama listing has not been generated yet when you review this, the link will
resolve once it is — happy to re-check or adjust anything that would help it index."""


def main():
    tok = gh_token()
    # 先看有没有重复评论
    c, comments = api('/repos/%s/issues/%d/comments' % (REPO, NUM), tok)
    if isinstance(comments, list):
        for cm in comments:
            if 'About the Glama backlink' in (cm.get('body') or ''):
                print('已发过同名评论，跳过')
                return
        print('现有评论数:', len(comments))
    c, d = api('/repos/%s/issues/%d/comments' % (REPO, NUM), tok, method='POST',
               data={'body': COMMENT})
    print('POST comment ->', c)
    if c in (200, 201):
        print('url:', d.get('html_url'))
    else:
        print(str(d)[:300])


if __name__ == '__main__':
    main()
