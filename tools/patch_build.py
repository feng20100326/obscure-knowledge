# -*- coding: utf-8 -*-
"""patch build.py: title缩短 + dateUpdate meta"""
from pathlib import Path

f = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site\tools\build.py')
t = f.read_text(encoding='utf-8')

# 1) 首页 title 缩短
old1 = "<title>{E(SITE['name'])} · {E(SITE['tagline'])}（{len(ENTRIES)} 条）</title>"
new1 = "<title>{E(SITE['name'])}｜可溯源冷门知识库（{len(ENTRIES)}条）</title>"
t = t.replace(old1, new1)

# 2) 条目页加 dateUpdate meta（在 og:type 前插一行）
old2 = '<meta property="og:type" content="article">'
new2 = '<meta name="dateUpdate" content="{E(SITE[\'updated\'])}">\n<meta property="og:type" content="article">'
n = t.count(old2)
t = t.replace(old2, new2)

f.write_text(t, encoding='utf-8')
print(f'patched. og:type替换处数={n}')
print('dateUpdate出现次数:', t.count('dateUpdate'))
