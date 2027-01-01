# -*- coding: utf-8 -*-
"""Commit + push main, then move tag v2.1.0 onto it and force-push the tag.

Push retry order: default -> openssl -> proxy 7897 -> openssl+proxy 7890.
A release already created the tag on GitHub, so the local tag must be forced.
"""
import subprocess
import sys
import time

ROOT = r'C:\Users\35282\.dsh\bot\workspace\knowledge-site'
TAG = 'v2.1.0'

RETRY = [
    [],
    ['-c', 'http.sslBackend=openssl'],
    ['-c', 'http.proxy=http://127.0.0.1:7897'],
    ['-c', 'http.sslBackend=openssl', '-c', 'http.proxy=http://127.0.0.1:7890'],
]


def git(args):
    return subprocess.run(['git'] + args, cwd=ROOT, capture_output=True, text=True)


def push(args, label):
    for i, extra in enumerate(RETRY, 1):
        p = git(extra + args)
        if p.returncode == 0:
            print('%s ok (方式%d)' % (label, i))
            return True
        print('%s 失败(方式%d): %s' % (label, i, (p.stderr or p.stdout)[-180:]))
        time.sleep(5)
    return False


msg = "release(mcp): v2.1.0 - 20101 entries / 1208 categories"
p = git(['commit', '-m', msg])
print('commit:', (p.stdout or p.stderr).strip()[:200])
if p.returncode != 0 and 'nothing to commit' not in (p.stdout + p.stderr):
    sys.exit(1)

if not push(['push', 'origin', 'main'], 'push main'):
    sys.exit(2)

p = git(['tag', '-f', TAG])
print('tag:', (p.stdout or p.stderr).strip()[:160])
if not push(['push', '--force', 'origin', TAG], 'push tag'):
    sys.exit(3)

print('HEAD:', git(['log', '--oneline', '-1']).stdout.strip())
print('tags:', git(['tag', '-l', 'v2.1.0']).stdout.strip())
