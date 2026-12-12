# -*- coding: utf-8 -*-
"""批量给 tools/*.py 的 build_opener 加 ProxyHandler({})。
12-12 根因：Harness 注入 NO_PROXY/no_proxy 大小写双份代理变量，
urllib.request.getproxies() 抛异常 → 进程 native crash（退出码 4294967295）。
显式 ProxyHandler({}) 表示"不走环境代理"，直连。

注意：ming_probe.py 的 PROXY_OP 故意走代理，不改它（它已有显式 ProxyHandler）。
"""
import re
from pathlib import Path

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site\tools')

SKIP = {'ming_probe.py'}          # 已有显式代理处理
PAT = re.compile(r'(build_opener\()([^)]*?)(\))')

changed = []
for f in sorted(ROOT.glob('*.py')):
    if f.name in SKIP:
        continue
    src = f.read_text(encoding='utf-8')
    if 'ProxyHandler({})' in src:
        continue
    # 只改「一行内只有 build_opener(...)」的简单调用
    new_lines = []
    hit = False
    for line in src.split('\n'):
        if 'build_opener(' in line and 'ProxyHandler' not in line:
            m = PAT.search(line)
            if m and m.group(2).strip():
                line = line[:m.start()] + m.group(1) + 'u.ProxyHandler({}), ' + m.group(2) + m.group(3) + line[m.end():]
                hit = True
        new_lines.append(line)
    if hit:
        out = '\n'.join(new_lines)
        f.write_text(out, encoding='utf-8')
        changed.append(f.name)

print('已修改:', changed)
print('跳过(已有代理处理):', sorted(SKIP))
