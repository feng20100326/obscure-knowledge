# -*- coding: utf-8 -*-
"""为 appcypher/awesome-mcp-servers 创建 PR（带代理兜底与重试）。
分支已推好：feng20100326:add/obscure-knowledge-mcp
12-19 实测：GitHub API 偶发 SSL EOF 会被 urllib 报成 HTTP 404，需重试。
"""
import json
import ssl
import subprocess
import time
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler({'http': 'http://127.0.0.1:7897',
                                   'https': 'http://127.0.0.1:7897'}),
                   u.HTTPSHandler(context=CTX)),
]
PR_BODY = '''## Summary

Adds **偏门知识志 (Obscure Knowledge)** to the list — a Chinese-language knowledge base of obscure facts with an MCP server built for citation-grade use.

- **7,486+ entries** across **501 categories** (mineralogy, traditional Chinese medicine, ancient history, heraldry, linguistics, paleontology, ...)
- Every entry carries its **original source** (book / chapter / author) and a **confidence level**, so LLM answers can cite them instead of paraphrasing from memory
- Language: Chinese (zh-CN)

### Endpoints

| Purpose | URL |
|---|---|
| `llms.txt` index | https://feng20100326.github.io/obscure-knowledge/llms.txt |
| `llms-full.txt` index | https://feng20100326.github.io/obscure-knowledge/llms-full.txt |
| Machine-readable search index | https://feng20100326.github.io/obscure-knowledge/api/search-index.json |
| Full dataset (JSON / NDJSON for RAG) | https://feng20100326.github.io/obscure-knowledge/api/knowledge.json · /api/knowledge.jsonl |
| Per-entry plain Markdown | https://feng20100326.github.io/obscure-knowledge/md/<id>.md |
| Dataset manifest | https://feng20100326.github.io/obscure-knowledge/api/manifest.json |

### MCP server

Repository: https://github.com/feng20100326/obscure-knowledge/tree/main/mcp

Tools: `search_knowledge`, `get_entry`, `list_categories` (stdio, ships a `server.json`).

Only one list entry was added, at the bottom of the **Search & Web** category.'''


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, method='GET', data=None, retries=5):
    body = json.dumps(data).encode() if data is not None else None
    hdrs = {'Authorization': f'Bearer {tok}', 'User-Agent': 'dsh',
            'Accept': 'application/vnd.github+json'}
    if data is not None:
        hdrs['Content-Type'] = 'application/json'
    last = None
    for i in range(retries):
        for op in OPENERS:
            try:
                r = op.open(u.Request(f'https://api.github.com{path}', data=body,
                                      headers=hdrs, method=method), timeout=45)
                return json.loads(r.read().decode())
            except Exception as e:
                last = e
        time.sleep(2 * (i + 1))
    raise last


def main():
    tok = gh_token()

    # 先看是否已有同分支的 PR（避免重复）
    try:
        prs = api('/repos/appcypher/awesome-mcp-servers/pulls?state=all'
                  '&head=feng20100326:add/obscure-knowledge-mcp', tok)
        if isinstance(prs, list) and prs:
            print('PR 已存在:', prs[0]['html_url'], '| state:', prs[0]['state'])
            return
    except Exception as e:
        print('查重跳过:', str(e)[:60])

    pr = api('/repos/appcypher/awesome-mcp-servers/pulls', tok, 'POST', {
        'title': 'Add 偏门知识志 (Obscure Knowledge) MCP server',
        'head': 'feng20100326:add/obscure-knowledge-mcp',
        'base': 'main',
        'body': PR_BODY,
    })
    print('PR 已创建:', pr.get('html_url'))
    print('  state=%s files=%s +%s/-%s' % (pr.get('state'), pr.get('changed_files'),
                                            pr.get('additions'), pr.get('deletions')))


if __name__ == '__main__':
    main()
