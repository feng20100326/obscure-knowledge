# -*- coding: utf-8 -*-
"""在 YuzeHao2023/Awesome-MCP-Servers 的 Search & Web 段落底部插入我们的条目。
这是中文社区维护的列表（README 为中文），与我们的中文知识库最匹配。
"""
import base64
import json
import re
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
REPO = 'YuzeHao2023/Awesome-MCP-Servers'
ENTRY = ('- <img src="https://avatars.githubusercontent.com/u/259011161?v=4" height="14"/> '
         '[偏门知识志 Obscure Knowledge](https://github.com/feng20100326/obscure-knowledge) - '
         '搜索并引用中文维基的冷门知识，8349+ 条目覆盖 583 个分类，每条带原始出处与置信度分档，'
         '适合 RAG 管道与 LLM 规范引用。')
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


def api(path, tok, method='GET', data=None):
    body = json.dumps(data).encode() if data is not None else None
    h = {'Authorization': f'Bearer {tok}', 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    for i in range(4):
        for op in OPENERS:
            try:
                r = op.open(u.Request('https://api.github.com' + path, data=body,
                                      headers=h, method=method), timeout=45)
                return json.loads(r.read().decode())
            except Exception as e:
                last = e
        time.sleep(2)
    raise last


def main():
    tok = gh_token()
    # fork
    try:
        f = api(f'/repos/{REPO}/forks', tok, 'POST', {})
        print('fork:', f.get('full_name'))
    except Exception as e:
        print('fork 跳过:', str(e)[:90])

    fork = 'feng20100326/Awesome-MCP-Servers'
    info = api('/repos/' + fork + '/contents/README.md', tok)
    raw = base64.b64decode(info['content']).decode('utf-8')
    if 'feng20100326' in raw:
        print('已存在，跳过')
        return
    lines = raw.split('\n')

    # 定位 Search & Web 段落
    start = None
    for i, l in enumerate(lines):
        if l.startswith('#') and 'Search & Web' in l:
            start = i
            break
    if start is None:
        print('未找到 Search & Web 段落')
        return
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith('## ') or lines[j].startswith('## Category'):
            end = j
            break
    print('段落行 %d-%d' % (start, end))
    print('--- 段内尾部 ---')
    for l in lines[max(start, end - 8):end]:
        print('  |', l[:150])

    ins = end
    while ins > start and not lines[ins - 1].strip().startswith(('- ', '* ')):
        ins -= 1
    lines.insert(ins, ENTRY)
    new_raw = '\n'.join(lines)
    print('\n插入到行', ins)
    for l in lines[max(0, ins - 2):ins + 2]:
        print('  |', l[:150])

    branch = 'add/obscure-knowledge-mcp'
    # 建分支（从 main）
    try:
        main_sha = api('/repos/' + fork + '/git/ref/heads/main', tok)['object']['sha']
        api('/repos/' + fork + '/git/refs', tok, 'POST',
            {'ref': 'refs/heads/' + branch, 'sha': main_sha})
        print('\n分支已建:', branch)
    except Exception as e:
        print('\n分支已存在或失败:', str(e)[:90])

    api('/repos/' + fork + '/contents/README.md', tok, 'PUT', {
        'message': 'Add 偏门知识志 (Obscure Knowledge) MCP server to Search & Web',
        'content': base64.b64encode(new_raw.encode('utf-8')).decode(),
        'branch': branch,
    })
    print('README 已提交到 fork 分支')

    pr = api('/repos/' + REPO + '/pulls', tok, 'POST', {
        'title': 'Add 偏门知识志 (Obscure Knowledge) MCP server',
        'head': f'feng20100326:{branch}',
        'base': 'main',
        'body': PR_BODY,
    })
    print('\nPR 已创建:', pr.get('html_url'))
    print('  state=%s files=%s +%s/-%s' % (pr.get('state'), pr.get('changed_files'),
                                            pr.get('additions'), pr.get('deletions')))


if __name__ == '__main__':
    main()
