# -*- coding: utf-8 -*-
"""夜间批次断点续跑器：19:00 任务若因服务端故障/Harness 重启中断，可安全重跑。
逻辑：检查线上 total 与本地 total 的差距 → 若线上落后且本地已有新条目，则只做 build+push；
      若本地也没新内容，则重新抓取。全程幂等，不并发推同一分支。

用法：python tools/nightly_resume.py [--fetch N]
"""
import json
import subprocess
import sys
import time
import urllib.request as u
from datetime import datetime
from pathlib import Path

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
SITE = 'https://feng20100326.github.io/obscure-knowledge'
PY = sys.executable


def local_total():
    b = json.loads((ROOT / 'content' / 'wiki_entries.json').read_text(encoding='utf-8'))
    k = json.loads((ROOT / 'content' / 'knowledge.json').read_text(encoding='utf-8'))
    return len(b) + len(k.get('entries', []))


def live_total():
    try:
        import ssl
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        op = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=ctx))
        r = op.open(u.Request(SITE + '/api/manifest.json', headers={'User-Agent': 'dsh'}), timeout=45)
        return json.load(r).get('total')
    except Exception:
        return None


def run(cmd, timeout=1800):
    p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                       encoding='utf-8', errors='ignore', timeout=timeout)
    return p.returncode, (p.stdout or '') + (p.stderr or '')


def acquire_lock():
    """原子锁：防止定时任务与手工补跑同时抓取/推同一分支"""
    import os
    lock = ROOT / '_nightly.lock'
    try:
        fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
        return lock
    except FileExistsError:
        # 超过 60 分钟视为陈旧锁
        import time as _t
        try:
            if _t.time() - lock.stat().st_mtime > 3600:
                lock.unlink()
                fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                return lock
        except OSError:
            pass
        return None


def git_push():
    """串行推送，失败自动重试并切换 SSL 后端/代理，避免并发撞 pack 或 schannel 抖动"""
    run(['git', 'add', '-A'])
    rc, out = run(['git', 'commit', '-m', f"auto: nightly {datetime.now():%m-%d %H:%M}"], timeout=120)
    if rc != 0 and 'nothing to commit' not in out:
        print('commit 未成功:', out[-300:])
        return False
    attempts = [
        ['git', 'push', 'origin', 'main'],
        ['git', '-c', 'http.sslBackend=openssl', 'push', 'origin', 'main'],
        ['git', '-c', 'http.proxy=http://127.0.0.1:7890', 'push', 'origin', 'main'],
        ['git', '-c', 'http.sslBackend=openssl', '-c', 'http.proxy=http://127.0.0.1:7890', 'push', 'origin', 'main'],
    ]
    for i, cmd in enumerate(attempts):
        rc, out = run(cmd, timeout=300)
        if rc == 0:
            print(f'push ok（第{i+1}种方式）')
            return True
        print(f'push 失败(第{i+1}种):', out[-200:])
        time.sleep(10)
    return False


def main():
    lock = acquire_lock()
    if lock is None:
        print('SKIP: 已有夜间批次在运行（锁文件存在），本次不重复执行')
        return 0
    try:
        return _main()
    finally:
        try:
            lock.unlink()
        except OSError:
            pass


def _main():
    target = 700
    if '--fetch' in sys.argv:
        i = sys.argv.index('--fetch')
        target = int(sys.argv[i + 1])
    lt = local_total()
    ot = live_total()
    print(f'[{datetime.now():%H:%M:%S}] 本地={lt} 线上={ot}')

    # 线上落后 → 先补 build+push（本地已有抓到的新内容）
    if ot is not None and lt > ot:
        print(f'线上落后 {lt-ot} 条，先做 build+push（本地已有新内容）')
        run([PY, 'tools\\build.py'], timeout=600)
        git_push()
    else:
        print('本地与线上一致或线上更新，重新抓取')
        run([PY, '-u', 'tools\\fetch_wiki.py', str(target)], timeout=3600)
        run([PY, 'tools\\build.py'], timeout=600)
        git_push()

    # 部署守护
    rc, out = run([PY, 'tools\\deploy_guard.py', str(local_total())], timeout=1200)
    print(out[-800:])
    run([PY, 'tools\\indexnow.py'], timeout=300)
    print(f'[{datetime.now():%H:%M:%S}] 线上={live_total()} 本地={local_total()}')


if __name__ == '__main__':
    main()
