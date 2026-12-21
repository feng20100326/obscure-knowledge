# -*- coding: utf-8 -*-
"""给仓库 README 与 mcp/README.md 加 Glama backlink 徽章（punkpeye 合并前会检查）。"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLAMA = 'https://glama.ai/mcp/servers/io.github.feng20100326%2Fobscure-knowledge'
BADGE = ('[![Glama](https://img.shields.io/badge/Glama-目录-blue'
         '?logo=glama&logoColor=white)](%s)' % GLAMA)
MARK = '<!-- glama-badge -->'


def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def write(p, t):
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)


def inject_after_h1(text, block):
    if MARK in text:
        # 已在，重新生成徽章段
        text = re.sub(re.escape(MARK) + r'.*?' + re.escape(MARK),
                      MARK + '\n' + block + '\n' + MARK, text, flags=re.S)
        return text, False
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if line.startswith('# '):
            # 跳过标题后的徽章行区，找到第一个非空非徽章行
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or lines[j].strip().startswith('[!') or
                                      lines[j].strip().startswith('![') or
                                      lines[j].strip().startswith('<')):
                j += 1
            new = lines[:j] + ['', MARK, block, MARK] + lines[j:]
            return '\n'.join(new), True
    return text, False


def main():
    for rel in ('README.md', 'mcp/README.md'):
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            print('SKIP (missing):', rel)
            continue
        t = read(p)
        block = ('[![Glama 目录收录](https://img.shields.io/badge/Glama-MCP_%E6%94%B6%E5%BD%95-blue'
                 '?logo=glama&logoColor=white)](' + GLAMA + ')  \n'
                 '本服务器已收录于官方 MCP Registry 与 Glama 目录。')
        nt, changed = inject_after_h1(t, block)
        if changed or nt != t:
            write(p, nt)
            print('UPDATED:', rel)
        else:
            print('unchanged:', rel)


if __name__ == '__main__':
    main()
