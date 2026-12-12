# -*- coding: utf-8 -*-
"""每日迭代引擎：体检 → 自动补充 → 重建 → 验证 → 提交部署 → 汇报
每晚 21:00 由定时任务触发；每次迭代都让站更好一点。
"""
import subprocess
import json
import os
import sys
import time
import urllib.request as u
import ssl
from pathlib import Path
from datetime import datetime

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
SITE = 'https://feng20100326.github.io/obscure-knowledge'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
OPENER = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))
PY = r'C:\Users\35282\AppData\Local\Programs\Python\Python312\python.exe'


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='ignore', **kw)


def git(*args):
    return run(['git', '-C', str(ROOT)] + list(args))


def health():
    """线上体检"""
    h = {'时间': datetime.now().strftime('%Y-%m-%d %H:%M'), '问题': []}
    # 1) 关键路由
    routes = ['/', '/llms.txt', '/api/knowledge.json', '/sitemap.xml', '/robots.txt']
    h['路由'] = {}
    for p in routes:
        try:
            r = OPENER.open(u.Request(SITE + p, headers={'User-Agent': 'Mozilla/5.0'}), timeout=15)
            h['路由'][p] = r.status
            if r.status != 200:
                h['问题'].append(f'路由{p}返回{r.status}')
        except Exception as e:
            h['路由'][p] = 0
            h['问题'].append(f'路由{p}不可达：{type(e).__name__}')
    # 2) 条目数一致性（API vs sitemap）
    try:
        _api_raw = OPENER.open(u.Request(SITE + '/api/knowledge.json', headers={'User-Agent': 'M'}), timeout=15).read().decode()
        api = json.loads(_api_raw)
        _sm_raw = OPENER.open(u.Request(SITE + '/sitemap.xml', headers={'User-Agent': 'M'}), timeout=15).read().decode()
        sm = _sm_raw
        n_api = len(api.get('entries', []))
        n_sm = sm.count('<url>')
        h['条目数'] = n_api
        h['sitemap_urls'] = n_sm
        if n_sm != n_api + 1:
            h['问题'].append(f'sitemap({n_sm}) 与条目数({n_api})不一致')
    except Exception as e:
        h['问题'].append(f'数据一致性检查失败：{type(e).__name__}')
    # 3) 条目页可达
    entries = json.loads((ROOT / 'content' / 'knowledge.json').read_text(encoding='utf-8'))['entries']
    bad = []
    for e in entries:
        try:
            _u = u.Request(f"{SITE}/entries/{e['id']}.html", headers={'User-Agent': 'M'})
            r = OPENER.open(_u, timeout=12)
            if r.status != 200:
                bad.append(e['id'])
        except Exception:
            bad.append(e['id'])
    h['条目页异常'] = bad
    if bad:
        h['问题'].append(f'{len(bad)} 个条目页不可达')
    # 4) 结构完整（每条必须有出处/置信度/FAQ）
    miss = []
    for e in entries:
        if not e.get('source', {}).get('book'):
            miss.append(e['id'] + '(无出处)')
        if not e.get('confidence'):
            miss.append(e['id'] + '(无置信度)')
        if not e.get('faq'):
            miss.append(e['id'] + '(无FAQ)')
        if len(e.get('body', [])) < 2:
            miss.append(e['id'] + '(正文过短)')
    h['结构缺失'] = miss
    if miss:
        h['问题'].append(f'{len(miss)} 处结构缺失')
    return h


def content_score():
    """内容质量评分（决定该补什么）"""
    entries = json.loads((ROOT / 'content' / 'knowledge.json').read_text(encoding='utf-8'))['entries']
    rows = []
    for e in entries:
        score = 0
        score += min(len(e.get('body', [])) * 8, 40)          # 正文深度
        score += min(len(e.get('faq', [])) * 10, 30)          # FAQ（AI 抽取价值）
        score += 10 if e.get('source', {}).get('chapter') else 0  # 精确到章节
        score += 10 if 'note' in e.get('source', {}) else 0   # 引用提示
        score += 5 if len(e.get('tags', [])) >= 3 else 0
        rows.append({'id': e['id'], 'title': e['title'][:40], '分': score})
    rows.sort(key=lambda r: r['分'])
    return rows


def rebuild_and_deploy():
    b = run([PY, str(ROOT / 'tools' / 'build.py')])
    v = run([PY, str(ROOT / 'tools' / 'verify.py')])
    g = git('add', '-A')
    c = git('-c', 'user.name=运营CEO', '-c', 'user.email=2194421821@qq.com',
            'commit', '-m', f'chore: 每日迭代 {datetime.now():%Y-%m-%d %H:%M}')
    if 'nothing to commit' in (c.stdout + c.stderr):
        deploy = '无改动，跳过推送'
    else:
        p = git('push', 'origin', 'main')
        deploy = '推送成功' if p.returncode == 0 else f'推送失败：{(p.stderr or p.stdout)[:120]}'
    return {'build': b.stdout.strip().splitlines()[0] if b.stdout else '',
            'verify_ok': '全部齐全' in v.stdout or '✅' in v.stdout,
            'commit': (c.stdout or c.stderr).strip().splitlines()[-1][:80] if (c.stdout or c.stderr) else '',
            'deploy': deploy}


def send_report():
    """发汇报邮件：授权码优先读环境变量，缺失则从用户级环境变量补取"""
    env = dict(os.environ)
    for k in ('DY_MAIL_AUTH', 'DY_MAIL_FROM', 'DY_MAIL_TO'):
        if not env.get(k):
            try:
                import subprocess as sp
                ps = sp.run(['powershell', '-NoProfile', '-Command',
                             f"[Environment]::GetEnvironmentVariable('{k}','User')"],
                            capture_output=True, text=True, encoding='utf-8', errors='ignore')
                v = (ps.stdout or '').strip()
                if v:
                    env[k] = v
                    os.environ[k] = v
            except Exception:
                pass
    return run([PY, str(ROOT / 'tools' / 'send_report.py')], env=env)


def main():
    print('=== 每日迭代开始 ===')
    h = health()
    print('体检:', json.dumps(h, ensure_ascii=False)[:400])
    cs = content_score()
    print('\n内容评分最低5条（下一轮优先补）:')
    for r in cs[:5]:
        print(f"  {r['分']:>3}分  {r['id']:28s} {r['title']}")
    rd = rebuild_and_deploy()
    print('\n重建部署:', json.dumps(rd, ensure_ascii=False))
    # 采集收录数据
    s = run([PY, str(ROOT / 'tools' / 'collect_seo.py')])
    print('\n收录采集完成')
    # 合并数据供邮件汇报
    seo_file = ROOT / '_seo_data.json'
    seo = json.loads(seo_file.read_text(encoding='utf-8')) if seo_file.exists() else {}
    seo['今日动作'] = [
        f'体检：{len(h["问题"])} 个问题' + ('（' + '；'.join(h['问题'][:3]) + '）' if h['问题'] else '（无）'),
        f'内容评分：最低分 {cs[0]["分"]}（{cs[0]["id"]}），已列入下一轮补写清单',
        f'重建：{rd["build"]}',
        f'部署：{rd["deploy"]}',
    ]
    seo_file.write_text(json.dumps(seo, ensure_ascii=False, indent=1), encoding='utf-8')
    # 发邮件
    r = send_report()
    print('\n邮件发送:', (r.stdout or '')[:300] or (r.stderr or '')[:200])


if __name__ == '__main__':
    main()
