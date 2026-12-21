# -*- coding: utf-8 -*-
"""在 punkpeye/awesome-mcp-servers 的 Search & Data Extraction 段落末尾追加我们的条目。

该段落并非严格字母序：观察其末尾（新提交条目都追加在最后），
因此按仓库实际惯例追加到段落末尾。
"""
import io
import os
import re

REPO = r'C:\Users\35282\.dsh\bot\workspace\_discover\awesome-mcp-servers-punkpeye'
README = os.path.join(REPO, 'README.md')

NAME = 'io.github.feng20100326/obscure-knowledge'
REPO_URL = 'https://github.com/feng20100326/obscure-knowledge'
GLAMA_SLUG = 'feng20100326/obscure-knowledge'
GLAMA = 'https://glama.ai/mcp/servers/' + GLAMA_SLUG
BADGE = ('[![%s MCP server](%s/badges/score.svg)](%s)'
         % (GLAMA_SLUG, GLAMA, GLAMA))
# 📇 TypeScript/JavaScript · 🏠 Local Service · 🍎 macOS · 🪟 Windows · 🐧 Linux
LINE = ('- [%s](%s) %s 📇 🏠 🍎 🪟 🐧 - '
        'Search and cite a traceable Chinese knowledge base of 8,891 obscure facts '
        '(history, minerals, drugs, biology, language, scholarship) across 602 subject '
        'categories; every entry carries its original source (book/chapter/author), a '
        'confidence tier and a citation hint, so agents can quote with provenance. '
        'Tools: `search_knowledge`, `get_entry`, `list_categories`. Install: download the '
        '`.mcpb` bundle from the release, or run `node mcp/server.mjs`.\n'
        % (NAME, REPO_URL, BADGE))


def main():
    with io.open(README, encoding='utf-8') as f:
        t = f.read()
    lines = t.split('\n')

    for kw in ('obscure-knowledge', 'feng20100326', '偏门'):
        if kw.lower() in t.lower():
            print('ALREADY PRESENT (%s) -> 跳过' % kw)
            return

    idx = None
    for i, l in enumerate(lines):
        if l.startswith('###') and 'Search & Data Extraction' in l:
            idx = i
            break
    if idx is None:
        print('SECTION NOT FOUND')
        return
    end = len(lines)
    for j in range(idx + 1, len(lines)):
        if lines[j].startswith('#'):
            end = j
            break

    # 段落最后一个条目行
    last_entry = None
    for i in range(idx + 1, end):
        if lines[i].strip().startswith('- ['):
            last_entry = i
    if last_entry is None:
        print('NO ENTRIES FOUND')
        return

    pos = last_entry + 1
    lines.insert(pos, LINE.rstrip('\n'))
    out = '\n'.join(lines)
    with io.open(README, 'w', encoding='utf-8', newline='\n') as f:
        f.write(out)
    print('INSERTED at line', pos)
    print('--- context ---')
    for k in range(max(0, pos - 3), min(len(lines), pos + 2)):
        print('  %5d: %s' % (k, lines[k][:200]))


if __name__ == '__main__':
    main()
