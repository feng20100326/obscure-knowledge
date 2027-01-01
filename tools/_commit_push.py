# -*- coding: utf-8 -*-
"""git add -A + commit + push origin main, with the documented retry order.

Usage: python tools/_commit_push.py "commit message"
Retry order: default -> openssl -> proxy 7897 -> openssl + proxy 7890.
"""
import subprocess
import sys
import time

ROOT = r'C:\Users\35282\.dsh\bot\workspace\knowledge-site'
RETRY = [
    [],
    ['-c', 'http.sslBackend=openssl'],
    ['-c', 'http.proxy=http://127.0.0.1:7897'],
    ['-c', 'http.sslBackend=openssl', '-c', 'http.proxy=http://127.0.0.1:7890'],
]


def git(args):
    return subprocess.run(['git'] + args, cwd=ROOT, capture_output=True, text=True)


def main():
    msg = sys.argv[1] if len(sys.argv) > 1 else 'auto: update'
    git(['add', '-A'])
    st = git(['status', '--porcelain'])
    print('changed files:', len([l for l in st.stdout.splitlines() if l.strip()]))
    p = git(['commit', '-m', msg])
    if p.returncode != 0:
        print('commit:', (p.stdout + p.stderr).strip()[:200])
        if 'nothing to commit' not in (p.stdout + p.stderr):
            sys.exit(1)
    for i, extra in enumerate(RETRY, 1):
        p = git(extra + ['push', 'origin', 'main'])
        if p.returncode == 0:
            print('push ok (方式%d)' % i)
            print(git(['log', '--oneline', '-1']).stdout.strip())
            return
        print('push 失败(方式%d): %s' % (i, (p.stderr or p.stdout)[-180:]))
        time.sleep(5)
    sys.exit(2)


if __name__ == '__main__':
    main()
