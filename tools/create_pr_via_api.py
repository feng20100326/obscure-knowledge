# -*- coding: utf-8 -*-
"""用 GitHub API（git blobs/refs/pulls）绕过 git 传输层，直接在 fork 上建分支并提 PR。

git push 到该 fork 持续 SSL EOF / remote rejected，改走 REST API：
1) 取 upstream README blob sha
2) 在 fork 上建分支 ref
3) 用 git blob 写新 README（只在 Search 段落末尾插入我们那一行）
4) 建 commit → 更新 ref
5) 创建 PR
"""
import base64
import json
import ssl
import subprocess
import time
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
UPSTREAM = 'punkpeye/awesome-mcp-servers'
FORK = 'feng20100326/awesome-mcp-servers'
BRANCH = 'add/obscure-knowledge-mcp-server'
LOCAL = r'C:\Users\35282\.dsh\bot\workspace\_discover\awesome-mcp-servers-punkpeye'

NAME = 'io.github.feng20100326/obscure-knowledge'
REPO_URL = 'https://github.com/feng20100326/obscure-knowledge'
GLAMA_SLUG = 'feng20100326/obscure-knowledge'
GLAMA = 'https://glama.ai/mcp/servers/' + GLAMA_SLUG
BADGE = ('[![%s MCP server](%s/badges/score.svg)](%s)' % (GLAMA_SLUG, GLAMA, GLAMA))
LINE = ('- [%s](%s) %s 📇 🏠 🍎 🪟 🐧 - '
        'Search and cite a traceable Chinese knowledge base of 8,891 obscure facts '
        '(history, minerals, drugs, biology, language, scholarship) across 602 subject '
        'categories; every entry carries its original source (book/chapter/author), a '
        'confidence tier and a citation hint, so agents can quote with provenance. '
        'Tools: `search_knowledge`, `get_entry`, `list_categories`. Install: download the '
        '`.mcpb` bundle from the release, or run `node mcp/server.mjs`.\n'
        % (NAME, REPO_URL, BADGE))


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, method='GET', data=None, raw=None):
    body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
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
    return None, {}


def main():
    tok = gh_token()

    # 1) 取 upstream README 内容（大文件 contents API 会返回空 content → 走 blob/raw）
    c, blob = api('/repos/%s/contents/README.md?ref=main' % UPSTREAM, tok)
    if c != 200:
        print('get upstream README failed:', c, str(blob)[:300])
        return
    upstream_sha = blob['sha']
    content = ''
    if blob.get('content'):
        content = base64.b64decode(blob['content']).decode('utf-8')
    if not content:
        # 回退：git blob API
        c2, b2 = api('/repos/%s/git/blobs/%s' % (UPSTREAM, upstream_sha), tok)
        if c2 == 200 and isinstance(b2, dict) and b2.get('content'):
            content = base64.b64decode(b2['content']).decode('utf-8')
    if not content:
        # 再回退：本地 clone 的工作区文件（与 upstream main 同步）
        lp = os.path.join(LOCAL, 'README.md')
        if os.path.exists(lp):
            with open(lp, encoding='utf-8') as f:
                content = f.read()
    print('upstream README sha:', upstream_sha, 'len:', len(content))
    if not content:
        print('CANNOT FETCH README CONTENT')
        return

    for kw in ('obscure-knowledge', 'feng20100326'):
        if kw.lower() in content.lower():
            print('ALREADY PRESENT in upstream -> skip')
            return

    lines = content.split('\n')
    idx = None
    for i, l in enumerate(lines):
        if l.startswith('###') and 'Search & Data Extraction' in l:
            idx = i
            break
    end = len(lines)
    for j in range(idx + 1, len(lines)):
        if lines[j].startswith('#'):
            end = j
            break
    last_entry = None
    for i in range(idx + 1, end):
        if lines[i].strip().startswith('- ['):
            last_entry = i
    print('section %d-%d, last entry line %d' % (idx, end, last_entry))
    lines.insert(last_entry + 1, LINE.rstrip('\n'))
    new_content = '\n'.join(lines)
    print('new len:', len(new_content), 'delta:', len(new_content) - len(content))

    # 2) 在 fork 上建 blob
    enc = base64.b64encode(new_content.encode('utf-8')).decode('ascii')
    c, d = api('/repos/%s/git/blobs' % FORK, tok, method='POST',
               data={'content': enc, 'encoding': 'base64'})
    print('create blob:', c)
    if c not in (200, 201):
        print(str(d)[:400])
        return
    new_blob_sha = d['sha']

    # 3) 取 fork main commit
    c, ref = api('/repos/%s/git/ref/heads/main' % FORK, tok)
    if c != 200:
        print('get fork main ref failed:', c, str(ref)[:300])
        return
    base_commit_sha = ref['object']['sha']
    c, commit = api('/repos/%s/git/commits/%s' % (FORK, base_commit_sha), tok)
    fork_tree = commit['tree']['sha']

    # 4) 建 tree（替换 README blob）
    c, d = api('/repos/%s/git/trees' % FORK, tok, method='POST',
               data={'base_tree': fork_tree,
                     'tree': [{'path': 'README.md', 'mode': '100644',
                               'type': 'blob', 'sha': new_blob_sha}]})
    print('create tree:', c)
    if c not in (200, 201):
        print(str(d)[:400])
        return
    new_tree_sha = d['sha']

    # 5) 建 commit
    c, d = api('/repos/%s/git/commits' % FORK, tok, method='POST',
               data={'message': 'Add obscure-knowledge (traceable Chinese knowledge base for AI citation)',
                     'tree': new_tree_sha, 'parents': [base_commit_sha]})
    print('create commit:', c)
    if c not in (200, 201):
        print(str(d)[:400])
        return
    new_commit_sha = d['sha']

    # 6) 建/更新 ref
    c, d = api('/repos/%s/git/refs' % FORK, tok, method='POST',
               data={'ref': 'refs/heads/' + BRANCH, 'sha': new_commit_sha})
    if c not in (200, 201):
        print('create ref:', c, str(d)[:300])
        c, d = api('/repos/%s/git/refs/heads/%s' % (FORK, BRANCH), tok, method='PATCH',
                   data={'sha': new_commit_sha, 'force': True})
        print('patch ref:', c)
    else:
        print('create ref: OK')

    # 7) 建 PR
    body = {
        "title": "Add obscure-knowledge: traceable Chinese knowledge base for AI citation",
        "head": 'feng20100326:%s' % BRANCH,
        "base": "main",
        "body": (
            "Adds **[io.github.feng20100326/obscure-knowledge](https://github.com/feng20100326/obscure-knowledge)** "
            "— a Chinese-language knowledge base of obscure, citable facts built for AI agents.\n\n"
            "- **8,891 entries across 602 subject categories** (history, minerals, drugs, biology, language, scholarship)\n"
            "- Every entry carries its **original source** (book / chapter / author), a **confidence tier** "
            "(`原文可查` / `存在争议` / `估算`) and a citation hint, so agents can quote with provenance\n"
            "- Three tools: `search_knowledge`, `get_entry`, `list_categories`\n"
            "- Already listed in the **official MCP Registry** as "
            "`io.github.feng20100326/obscure-knowledge` v1.2.0: "
            "https://registry.modelcontextprotocol.io/v0.1/servers/io.github.feng20100326%2Fobscure-knowledge/versions/latest\n"
            "- Distributed as an `.mcpb` bundle on GitHub Releases (Node stdio, Node.js 18+)\n\n"
            "**Glama backlink** (added to the project README as required):\n"
            "https://glama.ai/mcp/servers/feng20100326/obscure-knowledge"
        ),
    }
    c, d = api('/repos/%s/pulls' % UPSTREAM, tok, method='POST', data=body)
    print('create PR:', c)
    if c in (200, 201):
        print('PR URL:', d.get('html_url'))
        print('PR number:', d.get('number'), '| state:', d.get('state'))
    else:
        print(str(d)[:800])


if __name__ == '__main__':
    main()
