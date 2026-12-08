# -*- coding: utf-8 -*-
"""首页模板加 dateUpdate meta"""
from pathlib import Path

f = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site\tools\build.py')
t = f.read_text(encoding='utf-8')

old = '<meta name="description" content="{E(SITE[\'description\'][:150])}">\n<link rel="canonical" href="{site_url()}">'
new = '<meta name="description" content="{E(SITE[\'description\'][:150])}">\n<meta name="dateUpdate" content="{E(SITE[\'updated\'])}">\n<link rel="canonical" href="{site_url()}">'
n = t.count(old)
t = t.replace(old, new)
f.write_text(t, encoding='utf-8')
print('replaced', n)
