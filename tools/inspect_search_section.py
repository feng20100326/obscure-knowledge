# -*- coding: utf-8 -*-
"""定位 punkpeye README 的 Search & Data Extraction 段落，输出其条目样例与插入点。"""
import io
import os
import re

REPO = r'C:\Users\35282\.dsh\bot\workspace\_discover\awesome-mcp-servers-punkpeye'
README = os.path.join(REPO, 'README.md')


def main():
    with io.open(README, encoding='utf-8') as f:
        t = f.read()
    lines = t.split('\n')

    idx = None
    for i, l in enumerate(lines):
        if l.startswith('###') and 'Search & Data Extraction' in l:
            idx = i
            break
    if idx is None:
        print('NOT FOUND')
        return
    print('标题行 %d: %s' % (idx, lines[idx]))
    end = len(lines)
    for j in range(idx + 1, len(lines)):
        if lines[j].startswith('#'):
            end = j
            break
    print('段落行范围: %d - %d' % (idx, end))

    print()
    print('--- 段落前 8 行 ---')
    print('\n'.join(lines[idx:idx + 8]))

    print()
    print('--- 段落尾部 20 行 ---')
    print('\n'.join(lines[max(idx, end - 20):end]))

    print()
    print('--- 该段落条目总数 ---')
    entries = [l for l in lines[idx:end] if l.strip().startswith('- [')]
    print(len(entries))
    print('--- 样例 5 条 ---')
    for e in entries[:5]:
        print('  ', e[:180])

    print()
    print('--- 按首字母排序判断插入点（找 o 开头的邻居）---')
    for i, e in enumerate(entries):
        m = re.match(r'-\s*\[([^\]]+)\]', e)
        if m:
            nm = m.group(1).lower()
            if nm.startswith('o') or nm.startswith('n'):
                print('  [%d] %s' % (i, e[:150]))


if __name__ == '__main__':
    main()
