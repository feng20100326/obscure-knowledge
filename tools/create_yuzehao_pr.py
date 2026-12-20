# -*- coding: utf-8 -*-
"""为 YuzeHao2023/Awesome-MCP-Servers 创建 PR。
12-20 关键修正：head 用简写 `feng20100326:<branch>`（不带仓库名）。
原因：GitHub 校验 head 时按"拥有者 + 分支名"在所有 fork 中查找，
我们有两个 fork（appcypher 的 awesome-mcp-servers 与 YuzeHao 的 Awesome-MCP-Servers-1）
都带 `add/obscure-knowledge-mcp` → 冲突 → 422 "field: head, code: invalid"。
用独特分支名 add/obscure-knowledge-zh-cn 即可唯一命中。
"""
import json
import ssl
import subprocess
import time
import urllib.error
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
UPSTREAM = 'YuzeHao2023/Awesome-MCP-Servers'
BRANCH = 'add/obscure-knowledge-zh-cn'
PR_BODY = '''## Summary

Adds **偏门知识志 (Obscure Knowledge)** to the list — a Chinese-language knowledge base of obscure facts with an MCP server built for citation-grade use.

- **8,349+ entries** across **583 categories** (mineralogy, traditional Chinese medicine, ancient history, heraldry, linguistics, paleontology, ...)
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
    h = {'Authorization': f'Bearer {tok}', 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    last = None
    for i in range(retries):
        for op in OPENERS:
            try:
                r = op.open(u.Request('https://api.github.com' + path, data=body,
                                      headers=h, method=method), timeout=45)
                return json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                return {'HTTP': e.code, 'body': e.read().decode('utf-8', 'ignore')[:400]}
            except Exception as e:
                last = e
        time.sleep(2 * (i + 1))
    raise last


def main():
    tok = gh_token()
    print('=== 查重 ===')
    prs = api(f'/repos/{UPSTREAM}/pulls?state=all&head=feng20100326%3A{BRANCH.replace("/", "%2F")}', tok)
    if isinstance(prs, list) and prs:
        print('已存在:', prs[0]['html_url'])
        return
    print('无重复')

    print('\n=== 创建 PR ===')
    res = api(f'/repos/{UPSTREAM}/pulls', tok, 'POST', {
        'title': 'Add 偏门知识志 (Obscure Knowledge) MCP server',
        'head': f'feng20100326:{BRANCH}',
        'base': 'main',
        'body': PR_BODY,
    })
    if res.get('html_url'):
        print('PR 已创建:', res['html_url'])
        print('  state=%s files=%s +%s/-%s' % (res.get('state'), res.get('changed_files'),
                                                res.get('additions'), res.get('deletions')))
    else:
        print('失败:', res)


if __name__ == '__main__':
    main()
