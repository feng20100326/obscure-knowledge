# -*- coding: utf-8 -*-
"""向 appcypher/awesome-mcp-servers 提交我们的 MCP server 条目。
规范（已读 CONTRIBUTING.md 确认）：
  - 逐条单独提 PR
  - 加到相关分类的**底部**
  - 先查重（已确认无重复）
  - 该列表**不要求** Glama backlink（与 punkpeye 不同）
"""
import json
import re
import ssl
import subprocess
import urllib.request as u
from pathlib import Path

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
REPO = 'appcypher/awesome-mcp-servers'
ENTRY = ('- <img src="https://avatars.githubusercontent.com/u/259011161?v=4" height="14"/> '
         '[偏门知识志 Obscure Knowledge](https://github.com/feng20100326/obscure-knowledge) - '
         'Search and cite obscure facts from Chinese Wikipedia — 7,486+ entries across 501 '
         'categories, each carrying its original source and a confidence level, for RAG '
         'pipelines and LLM citations. Chinese-language knowledge base.')


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, method='GET', data=None):
    op = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))
    body = json.dumps(data).encode() if data is not None else None
    hdrs = {'Authorization': f'Bearer {tok}', 'User-Agent': 'dsh',
            'Accept': 'application/vnd.github+json'}
    if data is not None:
        hdrs['Content-Type'] = 'application/json'
    r = op.open(u.Request(f'https://api.github.com{path}', data=body, headers=hdrs, method=method),
                timeout=45)
    return json.loads(r.read().decode())


def main():
    tok = gh_token()
    if not tok:
        print('缺少 GitHub 凭据')
        return

    # 1) fork
    print('=== fork ===')
    try:
        d = api(f'/repos/{REPO}/forks', tok, 'POST', {})
        print('  fork:', d.get('full_name'))
    except Exception as e:
        print('  fork 已存在或失败:', e)

    # 2) 拿 README 并插入
    print('\n=== 准备改动 ===')
    f = api(f'/repos/{REPO}/contents/README.md', tok)
    import base64
    raw = base64.b64decode(f['content']).decode('utf-8')
    lines = raw.split('\n')

    if 'feng20100326' in raw:
        print('  已存在，跳过')
        return

    # 定位 Search & Web 段落底部（下一个 ## 之前的最后一条列表项）
    start = None
    for i, l in enumerate(lines):
        if l.startswith('## ') and 'search-web' in l:
            start = i
            break
    if start is None:
        print('  未找到 Search & Web 段落')
        return
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith('## '):
            end = j
            break
    # 在段落末尾（空行/`<br />` 之前）插入
    ins = end
    while ins > start and not lines[ins - 1].strip().startswith('- '):
        ins -= 1
    lines.insert(ins, ENTRY)
    new_raw = '\n'.join(lines)

    print('  插入到行', ins)
    print('  上下文:')
    for l in lines[max(0, ins - 2):ins + 3]:
        print('   |', l[:130])

    # 3) 通过 GitHub API 直接提交到 fork 的分支
    print('\n=== 提交到 fork 分支 ===')
    fork = 'feng20100326/awesome-mcp-servers'
    branch = 'add/obscure-knowledge-mcp'
    try:
        api(f'/repos/{fork}/git/refs/heads/{branch}', tok, 'POST',
            {'ref': 'refs/heads/' + branch, 'sha': api(f'/repos/{fork}/git/ref/heads/main', tok)['object']['sha']})
        print('  分支已建')
    except Exception as e:
        print('  分支可能已存在:', str(e)[:80])

    api(f'/repos/{fork}/contents/README.md', tok, 'PUT', {
        'message': 'Add obscure-knowledge MCP server (cited Chinese knowledge base)',
        'content': base64.b64encode(new_raw.encode('utf-8')).decode(),
        'branch': branch,
    })
    print('  README 已提交')

    # 4) 提 PR
    print('\n=== 创建 PR ===')
    pr = api(f'/repos/{REPO}/pulls', tok, 'POST', {
        'title': 'Add 偏门知识志 (Obscure Knowledge) MCP server',
        'head': f'feng20100326:{branch}',
        'base': 'main',
        'body': '''## Summary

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

Only one list entry was added, at the bottom of the **Search & Web** category.''',
    })
    print('  PR:', pr.get('html_url'))


if __name__ == '__main__':
    main()
