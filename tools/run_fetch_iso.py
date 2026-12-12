# -*- coding: utf-8 -*-
"""隔离式抓取运行器：把 fetch_wiki.py 放到独立进程组里跑。
段错误/native crash 只会杀掉子进程，不会拖垮调用方 shell。
同时把全部输出落盘，便于事后诊断。

用法：python tools/run_fetch_iso.py [目标条数] [--log 路径]
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
PY = sys.executable


def main():
    args = sys.argv[1:]
    target = '400'
    logpath = ROOT / 'tools' / '_fetch_run.log'
    for i, a in enumerate(args):
        if a == '--log' and i + 1 < len(args):
            logpath = Path(args[i + 1])
        elif not a.startswith('--'):
            target = a

    # 独立进程组：CREATE_NEW_PROCESS_GROUP 让子进程不受调用方 ctrl-c 影响
    flags = getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
    with logpath.open('w', encoding='utf-8', errors='replace') as lg:
        p = subprocess.Popen(
            [PY, '-u', 'tools\\fetch_wiki.py', target],
            cwd=str(ROOT), stdout=lg, stderr=subprocess.STDOUT,
            creationflags=flags)
        t0 = time.time()
        rc = p.wait()
    dt = time.time() - t0
    print(f'退出码={rc} 耗时={dt:.0f}s 日志={logpath}')
    try:
        txt = logpath.read_text(encoding='utf-8', errors='replace')
        print('--- 日志尾部 ---')
        print('\n'.join(txt.splitlines()[-25:]))
    except Exception as e:
        print('读日志失败', e)
    return rc


if __name__ == '__main__':
    sys.exit(main())
