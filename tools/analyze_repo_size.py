# -*- coding: utf-8 -*-
"""分析仓库各目录的文件数与体积，为「瘦身」方案提供依据。

目标：把主分支的文件数从 35000+ 降到与已收录样本同量级（<300），
让 Glama 的爬虫能处理。

思路：static/ 是 GitHub Pages 的部署产物（每条目一个 html/json/md = 3 万+ 文件），
可以从主分支移除，改为在 GitHub Actions 里构建后再上传 artifact。
content/ 只有一个大 JSON 文件（保留）。
"""
import io
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dir_stats(rel):
    p = os.path.join(ROOT, rel)
    n = 0
    size = 0
    if not os.path.isdir(p):
        return 0, 0
    for dp, dn, fn in os.walk(p):
        for f in fn:
            n += 1
            try:
                size += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return n, size


def main():
    print('=== 各目录文件数 / 体积 ===')
    total_n = 0
    total_s = 0
    for rel in ('static', 'content', 'tools', 'mcp', 'config', '.github', 'dist'):
        n, s = dir_stats(rel)
        total_n += n
        total_s += s
        print('  %-12s %7d 文件  %8.1f MB' % (rel, n, s / 1024 / 1024))
    root_files = [f for f in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, f))]
    print('  %-12s %7d 文件' % ('(根目录)', len(root_files)))
    print('  合计约 %d 文件' % (total_n + len(root_files)))

    print()
    print('=== static/ 内部构成 ===')
    for rel in ('static/entries', 'static/api/entry', 'static/md', 'static/api',
                'static/by-cat'):
        n, s = dir_stats(rel)
        if n:
            print('  %-22s %7d 文件  %8.1f MB' % (rel, n, s / 1024 / 1024))

    print()
    print('=== 瘦身方案评估 ===')
    print('  方案：static/ 不入库（.gitignore + git rm --cached），')
    print('        改由 .github/workflows/deploy.yml 在 CI 里跑 tools/build.py 再上传 artifact。')
    print('  效果：主分支文件数 %d → 约 %d' % (
        total_n + len(root_files), total_n - dir_stats('static')[0] + len(root_files) + 30))
    print('  代价：')
    print('    1) CI 需要能跑 build.py（纯 Python，本机可跑；CI 需装 Python）')
    print('    2) 本地 build 产物仍在 static/，只是不入库（本地开发不受影响）')
    print('    3) deploy_guard 需要改为先 push 再等 CI 构建（当前已是这个流程）')
    print('    4) 站点内容不进 Git 历史 → 无法回滚历史版本（Pages 部署产物本来也可回滚）')

    print()
    print('=== 验证 build.py 是否纯 Python 无外部依赖 ===')
    p = subprocess.run(['python', '-c', 'import ast,io,sys; ast.parse(io.open(r"%s",encoding="utf-8").read()); print("语法OK")'
                        % os.path.join(ROOT, 'tools', 'build.py')],
                       capture_output=True, text=True)
    print('  ', (p.stdout or p.stderr).strip()[:200])
    with io.open(os.path.join(ROOT, 'tools', 'build.py'), encoding='utf-8') as f:
        src = f.read()
    imports = [l.strip() for l in src.split('\n')
               if l.strip().startswith('import ') or l.strip().startswith('from ')]
    print('  import 清单:')
    for i in imports[:20]:
        print('    ', i[:100])


if __name__ == '__main__':
    main()
