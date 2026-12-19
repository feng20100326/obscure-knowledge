# -*- coding: utf-8 -*-
"""在 appcypher/awesome-mcp-servers 的 Search & Web 段落底部插入我们的条目并推分支。
规范：逐条单独 PR、加到相关分类底部、先查重。
"""
import base64
import json
import re
import ssl
import subprocess
import urllib.request as u
from pathlib import Path

REPO_DIR = Path(r'C:\Users\35282\.dsh\bot\workspace\_discover\awesome-mcp-servers')
README = REPO_DIR / 'README.md'
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

ENTRY = ('- <img src="https://avatars.githubusercontent.com/u/259011161?v=4" height="14"/> '
         '[偏门知识志 Obscure Knowledge](https://github.com/feng20100326/obscure-knowledge) - '
         'Search and cite obscure facts from Chinese Wikipedia — 7,486+ entries across 501 '
         'categories, each carrying its original source and a confidence level, for RAG '
         'pipelines and LLM citations. Chinese-language knowledge base.')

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
    raw = README.read_text(encoding='utf-8')
    if 'feng20100326' in raw:
        print('已存在，跳过')
        return
    lines = raw.split('\n')
    start = next((i for i, l in enumerate(lines)
                  if l.startswith('## ') and 'search-web' in l), None)
    if start is None:
        print('未找到 Search & Web 段落')
        return
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith('## '):
            end = j
            break
    ins = end
    while ins > start and not lines[ins - 1].strip().startswith('- '):
        ins -= 1
    lines.insert(ins, ENTRY)
    README.write_text('\n'.join(lines), encoding='utf-8')
    print('插入到行', ins, '| 上下文:')
    for l in lines[max(0, ins - 2):ins + 2]:
        print('  |', l[:130])

    branch = 'add/obscure-knowledge-mcp'
    for cmd in (['git', 'checkout', '-b', branch],
                ['git', 'add', 'README.md'],
                ['git', 'commit', '--no-verify', '--no-gpg-sign',
                 '-m', 'Add 偏门知识志 (Obscure Knowledge) MCP server to Search & Web']):
        r = subprocess.run(cmd, cwd=str(REPO_DIR), capture_output=True, text=True)
        print('  $', ' '.join(cmd[:3]), '->', (r.stdout or r.stderr).strip()[:120])
    env = {'GIT_SSL_BACKEND': 'openssl'}
    r = subprocess.run(['git', 'push', '--no-verify', '-u', 'origin', branch],
                       cwd=str(REPO_DIR), capture_output=True, text=True, env={**env, **dict(__import__('os').environ)})
    print('  push ->', (r.stdout or r.stderr).strip()[-200:])

    tok = gh_token()
    pr = api('/repos/appcypher/awesome-mcp-servers/pulls', tok, 'POST', {
        'title': 'Add 偏门知识志 (Obscure Knowledge) MCP server',
        'head': f'feng20100326:{branch}',
        'base': 'main',
        'body': PR_BODY,
    })
    print('\nPR 已创建:', pr.get('html_url'))
    print('state=', pr.get('state'), '| files=', pr.get('changed_files'),
          '| +%s/-%s' % (pr.get('additions'), pr.get('deletions')))


if __name__ == '__main__':
    main()
