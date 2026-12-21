# -*- coding: utf-8 -*-
"""查 punkpeye README：io.github.* 徽章格式、Legend emoji 规范、Knowledge & Memory 段落。"""
import io
import os
import re

REPO = r'C:\Users\35282\.dsh\bot\workspace\_discover\awesome-mcp-servers-punkpeye'
README = os.path.join(REPO, 'README.md')


def main():
    with io.open(README, encoding='utf-8') as f:
        t = f.read()
    lines = t.split('\n')

    print('########## A. io.github.* 条目样例 ##########')
    n = 0
    for l in lines:
        if 'io.github.' in l and l.strip().startswith('- ['):
            print('  ', l[:260])
            n += 1
            if n >= 6:
                break
    print('  (共找到 %d 条示例)' % n)

    print()
    print('########## B. Legend 图标说明 ##########')
    i = t.find('## Legend')
    if i >= 0:
        seg = t[i:i + 1800]
        for l in seg.split('\n'):
            if l.strip():
                print('  ', l[:190])

    print()
    print('########## C. Knowledge & Memory 段落 ##########')
    idx = None
    for i, l in enumerate(lines):
        if l.startswith('###') and 'Knowledge & Memory' in l:
            idx = i
            break
    if idx is not None:
        end = len(lines)
        for j in range(idx + 1, len(lines)):
            if lines[j].startswith('#'):
                end = j
                break
        entries = [l for l in lines[idx:end] if l.strip().startswith('- [')]
        print('  段落 %d-%d，条目 %d 条' % (idx, end, len(entries)))
        for e in entries[:6]:
            print('   ', e[:190])

    print()
    print('########## D. Node 服务的 emoji 用法 ##########')
    n = 0
    for l in lines:
        if l.strip().startswith('- [') and ('🟢' in l or '🟡' in l or '🔵' in l or 'node' in l.lower()):
            print('  ', l[:200])
            n += 1
            if n >= 5:
                break

    print()
    print('########## E. 全部 emoji 统计（前 25）##########')
    from collections import Counter
    c = Counter()
    for l in lines:
        if l.strip().startswith('- ['):
            for ch in l:
                if ord(ch) > 0x1F000:
                    c[ch] += 1
    for ch, n in c.most_common(25):
        print('  %s  %d' % (ch, n))


if __name__ == '__main__':
    main()
