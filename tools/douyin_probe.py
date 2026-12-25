# -*- coding: utf-8 -*-
"""抖音开放平台接口状态基线（每日 09:00 监控用）
每次探测后与基线比对：只有「新增可用接口」或「接口恢复」才算重大变化。
用法：python tools/douyin_probe.py
"""
import json
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
CLI = r'C:\Users\35282\AppData\Local\douyin-open-cli\bin\douyin-open-cli.exe'
STATE = ROOT / 'tools' / '_douyin_state.json'
VIDEO = r'C:\Users\35282\.dsh\bot\workspace\dh_win\out_book\B01_卖书demo_昆虫记.mp4'

# 已知状态基线（2026-12-10 实测）
KNOWN_DOWN = {
    'video upload': 'CLI 1.0.12 已移除该命令（unknown flag --file）；1.0.8 上为 err_no=28001056 官方下线',
    'video publish': 'CLI 1.0.12 已移除该命令（unknown flag --file）；1.0.8 上为 err_no=28001056 官方下线',
    'comment list': 'CLI 1.0.12 已移除 comment 命令组',
    'search video': 'CLI 1.0.12 已移除 search 命令组',
    'user profile': 'CLI 1.0.12 已移除 user profile',
    'follower-count': 'CLI 1.0.12 已移除 follower-count',
    # 12-13 用 4 个真实作品 id 复测，全部返回 28001007 item_id not available，
    # 而 video list 能正常返回作品列表 → 判定为官方下线作品文本解析能力，不是 id 选错。
    'video text': '官方已下线作品文本解析（err_no=28001007 item_id not available，多个真实 id 复测一致）',
}

PROBES = [
    ('video list', ['video', 'list']),
    ('video text', ['video', 'text', '--video-id', '7713190435950949285']),
    ('user favorites', ['user', 'favorites']),
    ('video upload', ['video', 'upload', '--file', VIDEO, '--dry-run']),
    ('video publish', ['video', 'publish', '--file', VIDEO, '--title', 'test', '--dry-run']),
    ('comment list', ['comment', 'list', '--video-id', '7713190435950949285']),
    ('search video', ['search', 'video', '--keyword', '冷门知识']),
    ('user profile', ['user', 'profile']),
    ('follower-count', ['user', 'follower-count']),
]


def run(args, timeout=90):
    try:
        p = subprocess.run([CLI] + args, capture_output=True, text=True,
                           encoding='utf-8', errors='ignore', timeout=timeout)
        raw = p.stdout or ''
        for line in raw.split('\n'):
            line = line.strip()
            if line.startswith('{'):
                try:
                    return json.loads(line)
                except Exception:
                    continue
        return None
    except subprocess.TimeoutExpired:
        return None
    except Exception:
        return None


def classify(j):
    if j is None:
        return 'TIMEOUT'
    if j.get('ok') is True:
        return 'OK'
    msg = (j.get('error') or {}).get('message') or (j.get('data') or {}).get('err_msg') or ''
    code = (j.get('error') or {}).get('code') or ''
    if 'unknown command' in msg or 'unknown flag' in msg:
        return 'REMOVED'
    if '28001056' in msg:
        return 'DOWN'
    if 'AUTH' in code.upper() or 'AUTH' in msg.upper():
        return 'AUTH'
    if '28001007' in msg:
        return 'ITEM_UNAVAILABLE'
    # 网络层瞬时失败（12-17 实测）："connection closed before complete response: EOF"
    # 是本机到 open.douyin.com 的链路抖动，第 3 次重试即恢复 —— 属网络问题不是接口下线。
    if 'REQUEST_FAILED' in code.upper() or 'EOF' in msg or 'connection closed' in msg:
        return 'NETWORK'
    return f'ERR:{code or "?"}'


def probe_with_retry(name, args, tries=3):
    """带重试的探测：网络瞬时失败（NETWORK）与服务端瞬时错误（API_ERROR）都重试。
    12-17 实测：user favorites / video list 第一次报 EOF、另一次报 API_ERROR，
    第 3 次即 OK —— 都是本机链路或抖音服务端的抖动，不是接口状态变化。
    12-25 实测：还出现过单次 AUTH（随后立即恢复 OK），属同类抖动，
    故 AUTH 也加入重试列表，避免把一次抖动误报成「接口状态变化」。"""
    last = 'TIMEOUT'
    for i in range(tries):
        r = classify(run(args))
        last = r
        if r not in ('NETWORK', 'TIMEOUT', 'ERR:API_ERROR', 'AUTH'):
            return r
        if i < tries - 1:
            time.sleep(4)
    return last


# 确定性状态：只有这些才允许写入基线。
# 其余（NETWORK / TIMEOUT / ERR:*）都是瞬时故障，绝不能污染基线，
# 否则明天链路恢复时会误报一次「变化」，造成连续两天的假警报。
STABLE = {'OK', 'REMOVED', 'DOWN', 'AUTH', 'ITEM_UNAVAILABLE'}


def main():
    results = {}
    for name, args in PROBES:
        results[name] = probe_with_retry(name, args)
    st = run(['auth', 'status'])
    auth = {}
    if st:
        d = st.get('data') or {}
        auth = {'logged_in': d.get('logged_in'), 'credential': d.get('credential_status'),
                'expires_at': d.get('expires_at'), 'reauth': d.get('reauthorization_required')}
    ver = subprocess.run([CLI, '-v'], capture_output=True, text=True, timeout=30)
    version = (ver.stdout or '').strip().splitlines()[-1] if ver.stdout else ''

    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    prev = {}
    if STATE.exists():
        try:
            prev = json.loads(STATE.read_text(encoding='utf-8')).get('results', {})
        except Exception:
            prev = {}

    # 变化检测：昨天不通今天通 = 恢复；昨天通今天不通 = 异常
    # **瞬时故障状态不算真实变化**（12-17）：NETWORK / TIMEOUT / ERR:* 是链路或服务端抖动，
    # 不是接口状态变了。若把它们记进 changes 写进基线，明天恢复时会再误报一次。
    changes = []
    for k, v in results.items():
        p = prev.get(k)
        if p and p != v:
            if v not in STABLE:
                continue          # 本次是瞬时故障，不算变化
            if p not in STABLE:
                changes.append(f'{k}: 上次因瞬时故障未测到 → {v}（需确认是否真实变化）')
                continue
            changes.append(f'{k}: {p} → {v}')
        if v == 'OK' and k in KNOWN_DOWN:
            changes.append(f'{k}: 官方已下线命令恢复可用（需立即验证）')

    # 写基线：**只有确定性状态才更新**（12-17 修复）
    # 瞬时故障项保留上一次的有效状态，避免污染基线造成连续两天的假警报。
    baseline = {}
    for k, v in results.items():
        p = prev.get(k)
        baseline[k] = v if v in STABLE else (p or v)

    STATE.write_text(json.dumps({'time': now, 'version': version, 'auth': auth,
                                 'results': baseline, 'changes': changes},
                                ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({'time': now, 'version': version, 'auth': auth,
                      'results': results, 'changes': changes},
                     ensure_ascii=False, indent=1))
    return changes


if __name__ == '__main__':
    main()
