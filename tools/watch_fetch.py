# -*- coding: utf-8 -*-
"""抓取内存看护：在子进程外侧监测 fetch_wiki.py 的内存增长，定位泄漏点。
用法：python tools/watch_fetch.py [目标条数]
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
PY = sys.executable


def rss_mb(pid):
    try:
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD),
                        ('PageFaultCount', wintypes.DWORD),
                        ('PeakWorkingSetSize', ctypes.c_size_t),
                        ('WorkingSetSize', ctypes.c_size_t),
                        ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
                        ('QuotaPagedPoolUsage', ctypes.c_size_t),
                        ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                        ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                        ('PagefileUsage', ctypes.c_size_t),
                        ('PeakPagefileUsage', ctypes.c_size_t)]

        c = PMC()
        c.cb = ctypes.sizeof(PMC)
        handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(c), c.cb)
        ctypes.windll.kernel32.CloseHandle(handle)
        return c.WorkingSetSize / 1024 / 1024
    except Exception:
        return -1


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else '30'
    p = subprocess.Popen([PY, '-u', 'tools\\fetch_wiki.py', target],
                         cwd=str(ROOT), stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True,
                         encoding='utf-8', errors='ignore')
    peak = 0
    t0 = time.time()
    while p.poll() is None:
        time.sleep(4)
        m = rss_mb(p.pid)
        if m > peak:
            peak = m
            print(f'T+{int(time.time()-t0):>4}s  RSS={m:8.0f}MB  (峰值)  私有提交约 {m*1.4:.0f}MB', flush=True)
        elif m > 0:
            print(f'T+{int(time.time()-t0):>4}s  RSS={m:8.0f}MB', flush=True)
    print(f'退出码 {p.returncode}，峰值 RSS {peak:.0f}MB', flush=True)


if __name__ == '__main__':
    main()
