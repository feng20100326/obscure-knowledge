# -*- coding: utf-8 -*-
"""诊断 PR head invalid：确认分支实际位置，用网络内唯一的 head 重试。"""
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
UPSTREAM = 'punkpeye/awesome-mcp-servers'
FORK = 'feng20100326/awesome-mcp-servers'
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


PR_BODY = {
    "title": "Add obscure-knowledge: traceable Chinese knowledge base for AI citation",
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


def main():
    tok = gh_token()
    print('########## A. fork 上的分支状态 ##########')
    c, d = api('/repos/%s/git/refs/heads/%s' % (FORK, BRANCH.replace('/', '%2F')), tok)
    print('  ref HTTP', c, str(d)[:200])
    c, d = api('/repos/%s/branches' % FORK, tok)
    if isinstance(d, list):
        print('  fork branches:', [b['name'] for b in d])

    print()
    print('########## B. 已有 PR（是否之前已建过）##########')
    c, d = api('/repos/%s/pulls?state=all&head=feng20100326%%3A%s'
               % (UPSTREAM, BRANCH.replace('/', '%2F')), tok)
    print('  HTTP', c, 'count', len(d) if isinstance(d, list) else str(d)[:200])

    print()
    print('########## C. 换 head 形式重试 ##########')
    for head in ('feng20100326:' + BRANCH,
                 FORK + ':' + BRANCH):
        body = dict(PR_BODY)
        body['head'] = head
        c, d = api('/repos/%s/pulls' % UPSTREAM, tok, method='POST', data=body)
        print('  head=%-70s -> %s' % (head, c))
        if c in (200, 201):
            print('   PR URL:', d.get('html_url'))
            print('   number:', d.get('number'), '| state:', d.get('state'))
            break
        else:
            print('   ', str(d)[:300])


if __name__ == '__main__':
    main()
