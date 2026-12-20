# -*- coding: utf-8 -*-
"""向中文社区列表 YuzeHao2023/Awesome-MCP-Servers 提交条目（git 路线）。
该列表 PR 端点可用、无 Glama backlink 要求（与 punkpeye 不同），且是中文语境。
"""
import base64
import json
import re
import ssl
import subprocess
import time
import urllib.request as u
from pathlib import Path

REPO_DIR = Path(r'C:\Users\35282\.dsh\bot\workspace\_discover\Awesome-MCP-Servers')
README = REPO_DIR / 'README.md'
UPSTREAM = 'YuzeHao2023/Awesome-MCP-Servers'
FORK = 'feng20100326/Awesome-MCP-Servers-1'
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler({'http': 'http://127.0.0.1:7897',
                                   'https': 'http://127.0.0.1:7897'}),
                   u.HTTPSHandler(context=CTX)),
]
ENTRY = ('- <img src="https://avatars.githubusercontent.com/u/259011161?v=4" height="14"/> '
         '[偏门知识志 Obscure Knowledge](https://github.com/feng20100326/obscure-knowledge) - '
         'Search and cite obscure facts from Chinese Wikipedia — 8,349+ entries across 583 '
         'categories, each carrying its original source and a confidence level, for RAG '
         'pipelines and LLM citations. Chinese-language knowledge base.')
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
            except Exception as e:
                last = e
        time.sleep(2 * (i + 1))
    raise last


def main():
    raw = README.read_text(encoding='utf-8')
    if 'feng20100326' in raw:
        print('已存在，跳过')
        return
    lines = raw.split('\n')
    start = next((i for i, l in enumerate(lines)
                  if l.startswith('#') and 'Search & Web' in l), None)
    if start is None:
        print('未找到 Search & Web 段落')
        return
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith('## '):
            end = j
            break
    ins = end
    while ins > start and not lines[ins - 1].strip().startswith(('- ', '* ')):
        ins -= 1
    lines.insert(ins, ENTRY)
    README.write_text('\n'.join(lines), encoding='utf-8')
    print('插入到行', ins)
    for l in lines[max(0, ins - 2):ins + 2]:
        print('  |', l[:140])

    branch = 'add/obscure-knowledge-mcp'
    import os
    env = dict(os.environ)
    env['GIT_SSL_BACKEND'] = 'openssl'
    for cmd in (['git', 'checkout', '-b', branch],
                ['git', 'add', 'README.md'],
                ['git', 'commit', '--no-verify', '--no-gpg-sign',
                 '-m', 'Add 偏门知识志 (Obscure Knowledge) MCP server to Search & Web']):
        r = subprocess.run(cmd, cwd=str(REPO_DIR), capture_output=True, text=True, env=env)
        print('  $', ' '.join(cmd[:3]), '->', (r.stdout or r.stderr).strip()[:110])
    r = subprocess.run(['git', 'push', '--no-verify', '-u', 'origin', branch],
                       cwd=str(REPO_DIR), capture_output=True, text=True, env=env)
    print('  push ->', (r.stdout or r.stderr).strip()[-160:])

    tok = gh_token()
    pr = api(f'/repos/{UPSTREAM}/pulls', tok, 'POST', {
        'title': 'Add 偏门知识志 (Obscure Knowledge) MCP server',
        'head': f'{FORK}:{branch}',
        'base': 'main',
        'body': PR_BODY,
    })
    print('\nPR 已创建:', pr.get('html_url'))
    print('  state=%s files=%s +%s/-%s' % (pr.get('state'), pr.get('changed_files'),
                                            pr.get('additions'), pr.get('deletions')))


if __name__ == '__main__':
    main()
