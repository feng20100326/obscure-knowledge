# -*- coding: utf-8 -*-
"""定位 appcypher/awesome-mcp-servers README 的插入位置并查重。"""
from pathlib import Path

F = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site\tools\_appcypher_readme.md')
b = F.read_text(encoding='utf-8')
lines = b.split('\n')

print('=== 查重 ===')
for kw in ('obscure', 'feng20100326', '偏门', 'wikipedia'):
    print('  %-14s %s' % (kw, kw.lower() in b.lower()))

print('\n=== 段落定位 ===')
for key, label in ((('search-web',), 'Search & Web'), (('research-data',), 'Research & Data'),
                   (('language',), 'Language & Translation')):
    start = None
    for i, l in enumerate(lines):
        if any(k in l for k in key) and l.startswith('#'):
            start = i
            break
    if start is None:
        print(f'--- {label}: 未找到 ---')
        continue
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith('## '):
            end = j
            break
    print(f'--- {label}: 行 {start}-{end}（{end-start} 行）---')
    print('  标题:', lines[start][:120])
    for l in lines[max(start, end - 8):end]:
        print('   |', l[:140])
    print()
