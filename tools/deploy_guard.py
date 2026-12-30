# -*- coding: utf-8 -*-
"""部署守护：推 main 后确认 GitHub Pages 部署成功且线上数据已更新；失败则重跑工作流并重试。
用法：python tools/deploy_guard.py [期望线上条目数]
"""
import json
import ssl
import subprocess
import sys
import time
import urllib.request as u
from pathlib import Path

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
SITE = 'https://feng20100326.github.io/obscure-knowledge'
REPO = 'feng20100326/obscure-knowledge'
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OP = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))
# 12-15 代理兜底：本机到 GitHub 的链路会断（Clash TUN fake-IP），直连全部失败时
# 自动依次尝试代理端口（7897 优先）。API 与 Pages 都要走。
_PROXIES = ['127.0.0.1:7897', '127.0.0.1:7890']
OPENERS = [OP] + [u.build_opener(
    u.ProxyHandler({'http': f'http://{_p}', 'https': f'http://{_p}'}),
    u.HTTPSHandler(context=CTX)) for _p in _PROXIES]


def open_any(req, timeout=45):
    """依次尝试直连与各代理端口，返回第一个成功的 response"""
    last = None
    for _op in OPENERS:
        try:
            return _op.open(req, timeout=timeout)
        except Exception as e:
            last = e
    raise last if last else RuntimeError('no opener')


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True, encoding='utf-8', errors='ignore')
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def gh(method, path, data=None):
    tok = gh_token()
    h = {'Authorization': f'Bearer {tok}', 'User-Agent': 'dsh', 'Accept': 'application/vnd.github+json'}
    body = json.dumps(data).encode() if data is not None else None
    req = u.Request(f'https://api.github.com{path}', data=body, headers=h, method=method)
    try:
        r = open_any(req, timeout=45)
        t = r.read().decode('utf-8', 'ignore')
        return r.status, (json.loads(t) if t.strip() else {})
    except u.HTTPError as e:
        return e.code, {'err': e.read().decode('utf-8', 'ignore')[:200]}
    except Exception as e:
        return 0, {'err': f'{type(e).__name__}: {str(e)[:100]}'}


def live_total():
    try:
        r = open_any(u.Request(SITE + '/api/manifest.json',
                               headers={'User-Agent': 'dsh'}), timeout=30)
        return json.load(r).get('total')
    except Exception:
        return None


def latest_run():
    st, j = gh('GET', f'/repos/{REPO}/actions/workflows/deploy.yml/runs?per_page=1')
    runs = j.get('workflow_runs') or []
    return runs[0] if runs else None


def redispatch():
    """重新触发一次部署工作流（workflow_dispatch）。
    12-27 实测：run 长时间卡在 queued 时（账号级 Actions 额度/预算被拦、
    或 runner 暂时拿不到），取消旧 run 再重新 dispatch 一个新的，
    额度一放开新 run 就能直接跑起来，不必等人工干预。"""
    st, j = gh('POST', f'/repos/{REPO}/actions/workflows/deploy.yml/dispatches',
               {'ref': 'main'})
    return st


def main():
    expect = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    deadline = time.time() + 900
    rerun_count = 0
    MAX_RERUN = 3        # 允许多次重跑（12-15：连续两次异常时一次不够）
    MAX_REDISPATCH = 3   # 卡在 queued 时的重新调度次数
    queued_since = None
    last_run_id = None
    while time.time() < deadline:
        run = latest_run()
        if run:
            concl = run.get('conclusion')
            st = run.get('status')
            lt = live_total()
            ok_live = (expect == 0) or (lt is not None and lt >= expect)
            print(f"[{time.strftime('%H:%M:%S')}] run={run['id']} {st}/{concl} | 线上 total={lt}"
                  f" | 期望>={expect} | {'OK' if ok_live else '未到位'}")
            if st == 'completed' and concl == 'success' and ok_live:
                print('DEPLOY_OK', json.dumps({'run': run['id'], 'total': lt}, ensure_ascii=False))
                return 0
            # **failure / cancelled / startup_failure 都要触发重跑**（12-15、12-19 实测）：
            # run 49551073604 是 completed/cancelled，守护只判 failure → 没重跑 → 部署超时。
            # run 50388601935 是 completed/startup_failure（workflow 在启动阶段就挂了，
            # 通常是 runner 分配/计费问题，不是代码问题）→ 同样必须重跑。
            # GitHub Pages 的 workflow_run 被取消通常是 concurrency 组冲突或并发上限。
            if st == 'completed' and concl in ('failure', 'cancelled', 'startup_failure') and rerun_count < MAX_RERUN:
                print(f'  → 部署 {concl}，触发重跑')
                gh('POST', f'/repos/{REPO}/actions/runs/{run["id"]}/rerun')
                rerun_count += 1
                time.sleep(30)
                continue
            if st == 'completed' and concl == 'success' and not ok_live and rerun_count < MAX_RERUN:
                print('  → 部署成功但线上数据未到位，触发重跑')
                gh('POST', f'/repos/{REPO}/actions/runs/{run["id"]}/rerun')
                rerun_count += 1
                time.sleep(30)
                continue
            # 【12-31 新增】run 长时间卡在 queued：账号级 Actions 预算/额度被拦时就是这个症状
            # （12-31 实测：账号的 Actions 预算规则额度 $0.00 → 100% → "Usage blocked"，
            #   所有 run 无限排队；对照实验：不使用 environment 的工作流同样卡住 → 账号级）。
            # 这里主动取消旧 run 并重新 dispatch 一个新的：额度放开后新 run 能直接跑起来。
            if st == 'queued':
                if run['id'] != last_run_id:
                    last_run_id = run['id']
                    queued_since = time.time()
                    print('  → run 卡在 queued（账号级额度/预算被拦时的典型症状），'
                          '将在 8 分钟后取消并重新调度')
                elif time.time() - queued_since > 480 and rerun_count < MAX_REDISPATCH:
                    print('  → queued 超 8 分钟：取消旧 run 并重新 dispatch')
                    gh('POST', f'/repos/{REPO}/actions/runs/{run["id"]}/cancel')
                    time.sleep(8)
                    print('  → dispatch ->', redispatch())
                    rerun_count += 1
                    last_run_id = None
                    queued_since = None
                    time.sleep(30)
                    continue
        else:
            print('  暂无工作流记录')
            if rerun_count < MAX_REDISPATCH:
                print('  → 主动 dispatch 一次')
                print('  → dispatch ->', redispatch())
                rerun_count += 1
                time.sleep(30)
                continue
        time.sleep(20)
    print('DEPLOY_TIMEOUT', json.dumps({'expect': expect, 'live': live_total()}, ensure_ascii=False))
    return 1


if __name__ == '__main__':
    sys.exit(main())
