# -*- coding: utf-8 -*-
"""检查 punkpeye README：查重 + 定位 Search & Web 段落格式与插入点。"""
import io
import os
import re

REPO = r'C:\Users\35282\.dsh\bot\workspace\_discover\awesome-mcp-servers-punkpeye'
README = os.path.join(REPO, 'README.md')


def main():
    with io.open(README, encoding='utf-8') as f:
        t = f.read()
    print('README len:', len(t))

    print()
    print('########## 查重 ##########')
    for kw in ('obscure', 'feng20100326', '偏门'):
        print('  %s -> %s' % (kw, kw.lower() in t.lower()))

    print()
    print('########## 章节标题 ##########')
    for line in t.split('\n'):
        if re.match(r'^#{2,4}\s', line):
            print('  ', line[:100])

    print()
    print('########## Search & Web 段落首尾 ##########')
    lines = t.split('\n')
    # 定位包含 Search & Web 的标题行
    idx = None
    for i, l in enumerate(lines):
        if l.startswith('#') and 'Search & Web' in l:
            idx = i
            break
    if idx is None:
        print('  NOT FOUND')
        return
    print('  标题行 %d: %s' % (idx, lines[idx]))
    print('  --- 段落前 3 行 ---')
    print('\n'.join(lines[max(0, idx - 3):idx + 3]))
    print('  --- 段落尾部 12 行 ---')
    end = idx + 1
    for j in range(idx + 1, len(lines)):
        if lines[j].startswith('#'):
            end = j
            break
    print('\n'.join(lines[max(idx, end - 12):end]))
    print('  --- 下一个标题 ---')
    print(lines[end] if end < len(lines) else 'EOF')


if __name__ == '__main__':
    main()
