# -*- coding: utf-8 -*-
"""查 fork 的父仓库网络；必要时新建 punkpeye 的专属 fork 并重建分支。"""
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
FORKS = ('feng20100326/awesome-mcp-servers', 'feng20100326/Awesome-MCP-Servers-1')
BRANCH = 'add/obscure-knowledge-mcp-server'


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
                                 headers=h, method=method), timeout=90)
            return r.getcode(), json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, {}


def main():
    tok = gh_token()
    print('########## A. 各 fork 的父仓库与 network ##########')
    for f in FORKS:
        c, d = api('/repos/%s' % f, tok)
        if c != 200:
            print('  %-40s HTTP %s' % (f, c))
            continue
        parent = d.get('parent', {}).get('full_name')
        src = d.get('source', {}).get('full_name')
        print('  %-40s parent=%s source=%s default=%s' % (f, parent, src, d.get('default_branch')))

    print()
    print('########## B. upstream 自身 ##########')
    c, d = api('/repos/%s' % UPSTREAM, tok)
    print('  HTTP', c, 'forks=%s default=%s' % (d.get('forks_count') if c == 200 else '?',
                                                 d.get('default_branch') if c == 200 else '?'))
    parent = (d.get('parent') or {}).get('full_name') if c == 200 else None
    source = (d.get('source') or {}).get('full_name') if c == 200 else None
    print('  parent=%s source=%s fork=%s' % (parent, source, d.get('fork') if c == 200 else '?'))

    print()
    print('########## C. 新建 punkpeye 专属 fork ##########')
    c, d = api('/repos/%s/forks' % UPSTREAM, tok, method='POST', data={})
    print('  create fork ->', c)
    if c in (200, 201):
        print('  new fork:', d.get('full_name'))
        time.sleep(8)
        new_fork = d.get('full_name')
    else:
        print('  ', str(d)[:400])
        # 已存在同名 fork 时，GitHub 会自动加后缀
        c2, forks = api('/repos/%s/forks?per_page=100&sort=newest' % UPSTREAM, tok)
        new_fork = None
        if isinstance(forks, list):
            for f in forks:
                if f.get('owner', {}).get('login') == 'feng20100326':
                    new_fork = f['full_name']
                    print('  existing fork of upstream:', new_fork)
                    break
        if not new_fork:
            print('  NO FORK FOUND')
            return

    print()
    print('########## D. 用新 fork 的分支建 PR ##########')
    # 把已有 commit 挂到新 fork 的同分支
    c, ref = api('/repos/feng20100326/awesome-mcp-servers/git/ref/heads/%s'
                 % BRANCH.replace('/', '%2F'), tok)
    if c != 200:
        print('  source ref failed:', c)
        return
    sha = ref['object']['sha']
    print('  source commit sha:', sha)

    c, d = api('/repos/%s/git/refs' % new_fork, tok, method='POST',
               data={'ref': 'refs/heads/' + BRANCH, 'sha': sha})
    print('  create ref on new fork:', c)
    if c not in (200, 201):
        print('  ', str(d)[:300])
        # 若新 fork 已有该 ref，改 patch
        c, d = api('/repos/%s/git/refs/heads/%s' % (new_fork, BRANCH.replace('/', '%2F')),
                   tok, method='PATCH', data={'sha': sha, 'force': True})
        print('  patch ref:', c, str(d)[:200])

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
    print('  create PR ->', c)
    if c in (200, 201):
        print('  PR URL:', d.get('html_url'))
        print('  number:', d.get('number'), '| state:', d.get('state'),
              '| mergeable_state:', d.get('mergeable_state'))
    else:
        print('  ', str(d)[:600])


if __name__ == '__main__':
    main()
