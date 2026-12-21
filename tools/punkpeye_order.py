# -*- coding: utf-8 -*-
"""检查 punkpeye Search 段落实际排序规律，确定正确插入点。"""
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
    end = len(lines)
    for j in range(idx + 1, len(lines)):
        if lines[j].startswith('#'):
            end = j
            break
    entries = []
    for i in range(idx + 1, end):
        l = lines[i]
        if l.strip().startswith('- ['):
            m = re.match(r'-\s*\[([^\]]+)\]', l)
            entries.append((i, m.group(1) if m else ''))
    print('条目数:', len(entries))
    print()
    print('前 20 个名称:')
    for i, n in entries[:20]:
        print('  %5d  %s' % (i, n))
    print()
    print('后 20 个名称:')
    for i, n in entries[-20:]:
        print('  %5d  %s' % (i, n))
    print()
    # 检查是否严格字母序
    names = [n.lower() for _, n in entries]
    sorted_names = sorted(names)
    print('严格字母序?', names == sorted_names)
    # 找第一个乱序位置
    for k in range(1, len(names)):
        if names[k] < names[k - 1]:
            print('  首个乱序: idx=%d  %s 之后是 %s' % (k, names[k - 1], names[k]))
            break
    # 统计前 30 是否有序
    print()
    print('包含 io.github. 的条目:')
    for i, n in entries:
        if 'io.github.' in n:
            print('  %5d  %s' % (i, n))


if __name__ == '__main__':
    main()
