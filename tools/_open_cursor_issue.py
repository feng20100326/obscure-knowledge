# -*- coding: utf-8 -*-
"""在 cursor/community-plugins 开 issue 请求收录我们（按他们既有的 issue 范式）。
先探测是否已有同类 issue 避免重复。
"""
import json
import ssl
import subprocess
import sys
import urllib.request as u
import urllib.error

sys.stdout.reconfigure(encoding='utf-8')
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
           u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX))]
REPO = 'cursor/community-plugins'

TITLE = 'Add obscure-knowledge: traceable Chinese knowledge base for AI citation'
BODY = """Hello — could you add our MCP server to the directory?

It is a traceable Chinese-language knowledge base where **every entry carries its original source (book / chapter / author) and a confidence level**, so agents can quote it with provenance instead of paraphrasing unsourced trivia. 13,101 entries across 694 subject domains (mineralogy, traditional Chinese medicine, ancient history, heraldry, linguistics, paleontology, …).

**Repository** — https://github.com/feng20100326/obscure-knowledge

- Manifest: [`.cursor-plugin/plugin.json`](https://github.com/feng20100326/obscure-knowledge/blob/main/.cursor-plugin/plugin.json) — name `obscure-knowledge`, version 1.7.0
- MCP configuration: [`.mcp.json`](https://github.com/feng20100326/obscure-knowledge/blob/main/.mcp.json) — stdio, one server entry `obscure-knowledge`
- License: MIT. Site: https://feng20100326.github.io/obscure-knowledge/

**Tools**

- `search_knowledge` — keyword search over the whole corpus; returns candidate ids with a one-line answer and its source
- `get_entry` — one entry: conclusion, body, FAQ, source (book / chapter / author), confidence level, citation prompt
- `list_categories` — all 694 domain categories

**Why this one needs a manual look.** The install is `node mcp/server.mjs` from a clone. We cannot publish to npm or to a container registry, so there is no package-runner command (`npx` / `uvx` / `docker`) for the scanner to use. The server itself is a thin stdio client over public HTTPS endpoints: it needs no credentials, opens no local port and reads nothing from the machine it runs on. A `.mcpb` bundle of the same server is published as well — https://github.com/feng20100326/obscure-knowledge/releases/download/v1.7.0/obscure-knowledge-mcp.mcpb

The same server is listed in the official MCP Registry as `io.github.feng20100326/obscure-knowledge` (v1.7.0, status active).

Happy to provide anything else you need for the review — thank you.
"""


def tok():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, t, method='GET', payload=None):
    h = {'Authorization': 'Bearer ' + t, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'}
    data = json.dumps(payload).encode() if payload is not None else None
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://api.github.com' + path, headers=h,
                                 data=data, method=method), timeout=120)
            body = r.read().decode('utf-8', 'ignore')
            try:
                return r.getcode(), json.loads(body)
            except Exception:
                return r.getcode(), body
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


T = tok()

# ① 是否已有同类 issue
code, iss = api('/repos/%s/issues?state=all&per_page=100' % REPO, T)
items = iss if isinstance(iss, list) else []
dup = [i for i in items if 'obscure-knowledge' in ((i.get('title') or '') + (i.get('body') or ''))]
print('已有提到 obscure-knowledge 的 issue: %d' % len(dup))
for i in dup:
    print('  #%s [%s] %s' % (i.get('number'), i.get('state'), i.get('title')))
if dup:
    print('不重复提交')
    raise SystemExit(0)

# ② 开 issue
code, r = api('/repos/%s/issues' % REPO, T, method='POST',
              payload={'title': TITLE, 'body': BODY})
print('HTTP', code)
if code in (200, 201):
    print('  编号 #%s' % r.get('number'))
    print('  链接 %s' % r.get('html_url'))
    print('  状态 %s' % r.get('state'))
else:
    print(str(r)[:600])
