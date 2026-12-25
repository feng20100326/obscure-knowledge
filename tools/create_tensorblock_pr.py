# -*- coding: utf-8 -*-
"""在 TensorBlock/awesome-mcp-servers 的 knowledge-management--memory.md 追加条目并提 PR。

规范（README「Add or Improve an Entry」）：
- 一条 markdown bullet：- [Server Name](https://github.com/owner/repo): 描述. Install: `npx pkg`.
- 编辑对应 docs/*.md 分类页即可，无需改 data/。
- 不要求 Glama backlink。
"""
import base64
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
UPSTREAM = 'TensorBlock/awesome-mcp-servers'
FORK = 'feng20100326/awesome-mcp-servers-tensorblock'
BRANCH = 'add/obscure-knowledge-mcp'
TARGET = 'docs/knowledge-management--memory.md'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'

ENTRY = (
    "- [Obscure Knowledge (io.github.feng20100326/obscure-knowledge)](https://github.com/feng20100326/obscure-knowledge): "
    "Chinese-language knowledge base of 11,048 obscure, citable facts across 649 subject categories "
    "(history, minerals, drugs, biology, language, scholarship); every entry carries its original source "
    "(book / chapter / author), a confidence tier and a citation hint, so agents can quote with provenance. "
    "3 tools (`search_knowledge`, `get_entry`, `list_categories`), stdio, no API key. "
    "Install: download the `.mcpb` bundle from the GitHub Release and run `node server.mjs` (Node.js 18+), "
    "or clone and `node mcp/server.mjs`. Official MCP Registry id: `io.github.feng20100326/obscure-knowledge`. "
    "Site: https://feng20100326.github.io/obscure-knowledge/ (llms.txt, AGENTS.md and JSON/JSONL search endpoints). MIT.\n"
)


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, method='GET', data=None, base='https://api.github.com', tries=4):
    body = json.dumps(data).encode() if data is not None else None
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    import time
    for i in range(tries):
        for o in OPENERS:
            try:
                r = o.open(u.Request(base + path, data=body, headers=h, method=method), timeout=120)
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


def raw(path, tok):
    h = {'User-Agent': 'dsh', 'Authorization': 'Bearer ' + tok}
    import time
    for i in range(5):
        for o in OPENERS:
            try:
                r = o.open(u.Request('https://raw.githubusercontent.com/' + path, headers=h), timeout=120)
                return r.getcode(), r.read().decode('utf-8', 'ignore')
            except Exception:
                pass
        time.sleep(3 + i * 3)
    return None, ''


def main():
    tok = gh_token()

    # 1) 取 upstream 目标文件
    c, content = raw('%s/HEAD/%s' % (UPSTREAM, TARGET), tok)
    if c != 200:
        print('取 upstream 文件失败', c)
        return
    print('upstream 文件 %d bytes' % len(content))
    for kw in ('obscure', 'feng20100326'):
        if kw.lower() in content.lower():
            print('已存在，跳过')
            return

    new_content = content.rstrip('\n') + '\n' + ENTRY
    print('新内容 %d bytes（+%d）' % (len(new_content), len(new_content) - len(content)))

    # 2) fork（GitHub 会自动加数字后缀，用返回的实际名字）
    global FORK
    c, d = api('/repos/%s' % FORK, tok)
    if c != 200:
        c, d = api('/repos/%s/forks' % UPSTREAM, tok, method='POST', data={})
        if isinstance(d, dict) and d.get('full_name'):
            FORK = d['full_name']
        print('create fork ->', c, FORK)
        if c not in (200, 201, 202):
            print(str(d)[:300])
            return
        import time
        time.sleep(10)
    else:
        print('fork 已存在:', FORK)

    # 3) 取 fork main
    c, ref = api('/repos/%s/git/ref/heads/main' % FORK, tok)
    if c != 200:
        print('fork main ref 失败', c, str(ref)[:200])
        return
    base_commit = ref['object']['sha']
    c, commit = api('/repos/%s/git/commits/%s' % (FORK, base_commit), tok)
    base_tree = commit['tree']['sha']
    print('fork main commit:', base_commit)

    # 4) blob
    enc = base64.b64encode(new_content.encode('utf-8')).decode('ascii')
    c, blob = api('/repos/%s/git/blobs' % FORK, tok, method='POST',
                  data={'content': enc, 'encoding': 'base64'})
    print('blob:', c)
    if c not in (200, 201):
        print(str(blob)[:300])
        return

    # 5) tree
    c, tree = api('/repos/%s/git/trees' % FORK, tok, method='POST',
                  data={'base_tree': base_tree,
                        'tree': [{'path': TARGET, 'mode': '100644', 'type': 'blob',
                                  'sha': blob['sha']}]})
    print('tree:', c)
    if c not in (200, 201):
        print(str(tree)[:300])
        return

    # 6) commit
    c, newc = api('/repos/%s/git/commits' % FORK, tok, method='POST',
                  data={'message': 'Add obscure-knowledge: traceable Chinese knowledge base for AI citation',
                        'tree': tree['sha'], 'parents': [base_commit]})
    print('commit:', c)
    if c not in (200, 201):
        print(str(newc)[:300])
        return

    # 7) ref
    c, d = api('/repos/%s/git/refs' % FORK, tok, method='POST',
               data={'ref': 'refs/heads/' + BRANCH, 'sha': newc['sha']})
    print('ref:', c, str(d)[:150])

    # 8) PR
    body = {
        "title": "Add obscure-knowledge: traceable Chinese knowledge base for AI citation",
        "head": 'feng20100326:%s' % BRANCH,
        "base": "main",
        "body": (
            "Adds **[Obscure Knowledge](https://github.com/feng20100326/obscure-knowledge)** "
            "to the Knowledge Management & Memory category.\n\n"
            "- **11,048 obscure, citable facts** across **649 subject categories** "
            "(history, minerals, drugs, biology, language, scholarship)\n"
            "- Every entry carries its **original source** (book / chapter / author), a "
            "**confidence tier** and a citation hint, so agents can quote with provenance\n"
            "- 3 tools: `search_knowledge`, `get_entry`, `list_categories` — stdio, no API key\n"
            "- Already listed in the **official MCP Registry** as "
            "`io.github.feng20100326/obscure-knowledge`: "
            "https://registry.modelcontextprotocol.io/v0.1/servers/io.github.feng20100326%2Fobscure-knowledge/versions/latest\n"
            "- Machine-readable exports for agents: `llms.txt`, `AGENTS.md`, "
            "`api/search-index.json`, `api/knowledge.jsonl`\n"
            "- Install: `.mcpb` bundle from the GitHub Release, or `node mcp/server.mjs` (Node.js 18+)\n\n"
            "Content is sourced from Chinese Wikipedia under CC BY-SA 4.0; the MCP server code is MIT."
        ),
    }
    c, d = api('/repos/%s/pulls' % UPSTREAM, tok, method='POST', data=body)
    print('PR:', c)
    if c in (200, 201):
        print('PR URL:', d.get('html_url'))
        print('number:', d.get('number'), '| state:', d.get('state'))
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               '_tensorblock_pr.txt'), 'w') as f:
            f.write(str(d.get('html_url')))
    else:
        print(str(d)[:600])


if __name__ == '__main__':
    main()
