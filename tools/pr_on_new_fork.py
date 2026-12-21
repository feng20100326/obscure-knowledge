# -*- coding: utf-8 -*-
"""在 punkpeye 专属 fork（awesome-mcp-servers-2）上重建分支并创建 PR。"""
import base64
import json
import os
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
FORK = 'feng20100326/awesome-mcp-servers-2'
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


def api(path, tok, method='GET', data=None):
    body = json.dumps(data).encode() if data is not None else None
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://api.github.com' + path, data=body,
                                 headers=h, method=method), timeout=120)
            return r.getcode(), json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, {}


def get_readme():
    """取 upstream README 全文（本地 clone 优先，内容与 upstream main 一致）。"""
    lp = os.path.join(LOCAL, 'README.md')
    if os.path.exists(lp):
        with open(lp, encoding='utf-8') as f:
            t = f.read()
        # 去掉我们自己插入的那行（若已在本地）
        t = '\n'.join(l for l in t.split('\n') if 'io.github.feng20100326/obscure-knowledge]' not in l)
        return t
    return ''


def main():
    tok = gh_token()

    content = get_readme()
    print('README len:', len(content))
    if not content:
        print('NO README')
        return
    for kw in ('obscure-knowledge', 'feng20100326'):
        if kw.lower() in content.lower():
            print('ALREADY PRESENT -> skip')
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
    print('section %d-%d last entry %d' % (idx, end, last_entry))
    lines.insert(last_entry + 1, LINE.rstrip('\n'))
    new_content = '\n'.join(lines)
    print('new len:', len(new_content))

    # 新 fork 的 main
    c, ref = api('/repos/%s/git/ref/heads/main' % FORK, tok)
    if c != 200:
        print('fork main ref failed:', c, str(ref)[:300])
        return
    base_commit = ref['object']['sha']
    c, commit = api('/repos/%s/git/commits/%s' % (FORK, base_commit), tok)
    if c != 200:
        print('fork commit failed:', c, str(commit)[:300])
        return
    base_tree = commit['tree']['sha']
    print('fork main commit:', base_commit, 'tree:', base_tree)

    enc = base64.b64encode(new_content.encode('utf-8')).decode('ascii')
    c, d = api('/repos/%s/git/blobs' % FORK, tok, method='POST',
               data={'content': enc, 'encoding': 'base64'})
    print('blob:', c)
    if c not in (200, 201):
        print(str(d)[:300])
        return
    blob_sha = d['sha']

    c, d = api('/repos/%s/git/trees' % FORK, tok, method='POST',
               data={'base_tree': base_tree,
                     'tree': [{'path': 'README.md', 'mode': '100644',
                               'type': 'blob', 'sha': blob_sha}]})
    print('tree:', c)
    if c not in (200, 201):
        print(str(d)[:300])
        return
    tree_sha = d['sha']

    c, d = api('/repos/%s/git/commits' % FORK, tok, method='POST',
               data={'message': 'Add obscure-knowledge (traceable Chinese knowledge base for AI citation)',
                     'tree': tree_sha, 'parents': [base_commit]})
    print('commit:', c)
    if c not in (200, 201):
        print(str(d)[:300])
        return
    commit_sha = d['sha']

    c, d = api('/repos/%s/git/refs' % FORK, tok, method='POST',
               data={'ref': 'refs/heads/' + BRANCH, 'sha': commit_sha})
    print('ref:', c, str(d)[:200])

    time.sleep(2)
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
    print('PR:', c)
    if c in (200, 201):
        print('PR URL:', d.get('html_url'))
        print('number:', d.get('number'), '| state:', d.get('state'),
              '| mergeable:', d.get('mergeable_state'))
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               'tools', '_punkpeye_pr.txt'), 'w') as f:
            f.write(str(d.get('html_url')))
    else:
        print(str(d)[:600])


if __name__ == '__main__':
    main()
