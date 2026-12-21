# -*- coding: utf-8 -*-
"""fork punkpeye/awesome-mcp-servers → 推分支 → 创建 PR（head 用简写 + 独特分支名）。"""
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
UPSTREAM = 'punkpeye/awesome-mcp-servers'
FORK = 'feng20100326/awesome-mcp-servers'
BRANCH = 'add/obscure-knowledge-mcp-server'
LOCAL = r'C:\Users\35282\.dsh\bot\workspace\_discover\awesome-mcp-servers-punkpeye'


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
                                 headers=h, method=method), timeout=60)
            return r.getcode(), json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, {}


def run(cmd, cwd=None, timeout=300):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or '') + (p.stderr or '')


def main():
    tok = gh_token()

    # 1) fork
    c, d = api('/repos/%s' % FORK, tok)
    print('fork repo exists:', c)
    if c != 200:
        c, d = api('/repos/%s/forks' % UPSTREAM, tok, method='POST', data={})
        print('create fork:', c)
        if c not in (200, 201):
            print(str(d)[:400])
            return
        import time
        time.sleep(6)

    # 2) 本地：加 fork remote、建分支、提交
    rc, out = run(['git', 'remote', 'remove', 'fork'], cwd=LOCAL)
    rc, out = run(['git', 'remote', 'add', 'fork', 'https://github.com/%s.git' % FORK], cwd=LOCAL)
    print('remote add:', rc, out.strip()[:120])
    rc, out = run(['git', 'checkout', '-b', BRANCH], cwd=LOCAL)
    print('checkout:', rc, out.strip()[:120])
    rc, out = run(['git', 'add', 'README.md'], cwd=LOCAL)
    rc, out = run(['git', '-c', 'user.name=feng20100326',
                   '-c', 'user.email=feng20100326@users.noreply.github.com',
                   'commit', '-m',
                   'Add obscure-knowledge (traceable Chinese knowledge base for AI citation)'],
                  cwd=LOCAL)
    print('commit:', rc, out.strip()[:200])

    # 3) push（按失败重试顺序）
    pushed = False
    for extra in ([], ['-c', 'http.sslBackend=openssl'],
                  ['-c', 'http.proxy=http://127.0.0.1:7897'],
                  ['-c', 'http.sslBackend=openssl', '-c', 'http.proxy=http://127.0.0.1:7897']):
        rc, out = run(['git'] + extra + ['push', '-u', 'fork', BRANCH], cwd=LOCAL, timeout=420)
        print('push %s -> rc=%d %s' % (extra, rc, out.strip()[-220:]))
        if rc == 0:
            pushed = True
            break
    if not pushed:
        print('PUSH FAILED')
        return

    # 4) 创建 PR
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
            "- Already listed in the **official MCP Registry**: "
            "`io.github.feng20100326/obscure-knowledge` v1.2.0 "
            "(https://registry.modelcontextprotocol.io/v0.1/servers/io.github.feng20100326%2Fobscure-knowledge/versions/latest)\n"
            "- Distributed as an `.mcpb` bundle on GitHub Releases (Node stdio, Node.js 18+)\n\n"
            "**Glama backlink** (added to the project README as required):\n"
            "https://glama.ai/mcp/servers/feng20100326/obscure-knowledge"
        ),
    }
    c, d = api('/repos/%s/pulls' % UPSTREAM, tok, method='POST', data=body)
    print('create PR:', c)
    if c in (200, 201):
        print('PR URL:', d.get('html_url'))
        print('PR number:', d.get('number'))
        print('state:', d.get('state'), '| mergeable_state:', d.get('mergeable_state'))
    else:
        print(str(d)[:700])


if __name__ == '__main__':
    main()
