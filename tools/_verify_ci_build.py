# -*- coding: utf-8 -*-
"""验证 CI 里的构建能跑通：模拟 Actions 环境（干净 checkout，无 static/）。

做法：把仓库导出成归档（不含 static/），解到临时目录，跑 tools/build.py，
确认能生成完整站点。
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    tmp = tempfile.mkdtemp(prefix='ci_sim_')
    print('临时目录:', tmp)
    try:
        # 用 git archive 导出 HEAD 之外的工作区状态不够（static 未提交），
        # 这里直接复制「除 static 外」的所有内容，模拟 Actions checkout
        print('复制仓库（排除 static/、.git/、node_modules/）…')
        shutil.copytree(
            ROOT, os.path.join(tmp, 'repo'),
            ignore=shutil.ignore_patterns('static', '.git', 'node_modules', '__pycache__',
                                          'dist', '.venv'))
        work = os.path.join(tmp, 'repo')
        print('  复制完成，static 存在?', os.path.exists(os.path.join(work, 'static')))

        print('跑 tools/build.py …')
        p = subprocess.run([sys.executable, '-u', 'tools/build.py'], cwd=work,
                           capture_output=True, text=True, encoding='utf-8', timeout=1800)
        print('  stdout:', (p.stdout or '').strip()[-400:])
        if p.returncode != 0:
            print('  stderr:', (p.stderr or '').strip()[-800:])
            print('  BUILD FAILED')
            return

        st = os.path.join(work, 'static')
        n = sum(len(f) for _, _, f in os.walk(st))
        print('  生成 static/ 文件数:', n)
        for f in ('index.html', 'api/manifest.json', 'api/search-index.json',
                  'api/knowledge.json', 'llms.txt', 'sitemap.xml', 'robots.txt',
                  'AGENTS.md', 'README.md'):
            pth = os.path.join(st, f)
            print('    %-24s %s' % (f, 'OK %d bytes' % os.path.getsize(pth)
                                    if os.path.exists(pth) else '缺失!'))
        rs = os.path.join(work, 'README.md')
        print('  README.md 大小:', os.path.getsize(rs))
        with io.open(rs, encoding='utf-8') as f:
            t = f.read()
        print('  README 含 mcpServers:', '"mcpServers"' in t)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
