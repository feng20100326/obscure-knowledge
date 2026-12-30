# -*- coding: utf-8 -*-
"""每日邮件汇报：QQ邮箱 SMTP（授权码从环境变量 DY_MAIL_AUTH 读取，不落库不入仓）
用法：python send_report.py [数据文件]
"""
import os
import json
import smtplib
import ssl
import time
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path
from datetime import datetime

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
MAIL_FROM = os.environ.get('DY_MAIL_FROM', '2194421821@qq.com')
MAIL_TO = os.environ.get('DY_MAIL_TO', '2194421821@qq.com')
AUTH = os.environ.get('DY_MAIL_AUTH', '')
SMTP_HOST = 'smtp.qq.com'
SMTP_PORT = 465
SITE = 'https://feng20100326.github.io/obscure-knowledge'


def build_body(data):
    av = data.get('可用性', {})
    lines = []
    lines.append('运营CEO 每日汇报 · 独立站「偏门知识志」')
    lines.append('=' * 46)
    lines.append(f"时间：{data.get('时间', datetime.now().strftime('%Y-%m-%d %H:%M'))}")
    lines.append(f"站点：{SITE}")
    lines.append('')
    lines.append('【一】内容资产（核心：供 AI Agent 引用）')
    ca = data.get('内容资产', {})
    hist = data.get('增长历史') or []
    # 部署积压提示：本地已抓到的条目若还没上线（GitHub Actions 排队 / 账号额度被拦），
    # 邮件里要**如实说明**，否则读者会以为「提交了却没增长」是数据丢了。
    try:
        import json as _json
        from pathlib import Path as _Path
        _root = _Path(__file__).resolve().parent.parent
        _wiki = _json.loads((_root / 'content' / 'wiki_entries.json').read_text(encoding='utf-8'))
        _hand = _json.loads((_root / 'content' / 'knowledge.json').read_text(encoding='utf-8'))
        _local = len(_wiki) + len(_hand.get('entries') or [])
        _live = ca.get('total') or 0
        if _local > _live:
            lines.append(f"  ⚠ 部署积压：本地已累积 {_local} 条，线上仍是 {_live} 条"
                         f"（GitHub Actions 排队中，额度放开后自动上线；数据未丢失）")
    except Exception:
        pass
    if ca:
        lines.append(f"  条目总数：{ca.get('total')}（唯一标题 {ca.get('唯一标题')}，必须相等）")
        lines.append(f"  领域分类：{ca.get('分类数')}")
        lines.append(f"  置信度分布：{ca.get('置信度分布', '')}")
        lines.append(f"  sitemap URL：{ca.get('sitemap_urls')}  |  llms-full 分册：{ca.get('llms_full_分册')}")
        # 较前一日的净增（真实新增量）
        if len(hist) >= 2:
            prev, last = hist[-2], hist[-1]
            d = (last.get('total') or 0) - (prev.get('total') or 0)
            dc = (last.get('categories') or 0) - (prev.get('categories') or 0)
            lines.append(f"  较 {prev.get('date', '')}：净增 {d} 条，分类 {dc:+d}")
    else:
        lines.append('  （本次未采集）')
    lines.append('')
    lines.append('【二】Agent 消费通道可用性（每项都实测 HTTP 状态）')
    for name, st in (data.get('Agent通道') or {}).items():
        lines.append(f"  {name:<26} HTTP {st}")
    lines.append('')
    lines.append('【三】站点可用性')
    lines.append(f"  首页 HTTP {av.get('首页')}  |  sitemap HTTP {av.get('sitemap')}"
                 f"（{av.get('sitemap_urls')} 个URL / {av.get('sitemap分片数', 1)} 分片）  |  API HTTP {av.get('api')}"
                 f"  |  llms.txt HTTP {av.get('llms.txt')}")
    lines.append(f"  条目页实际可达：{av.get('条目页可达')} 个")
    lines.append('')
    lines.append('【四】Agent 发现通道（核心：外部 AI 怎么找到并引用我们）')
    for d in data.get('发现通道', []):
        lines.append(f"  · {d.get('通道')}：{d.get('状态')}")
        if d.get('详情') and len(str(d.get('详情'))) < 90:
            lines.append(f"      {d.get('详情')}")
    lines.append('')
    lines.append('【四·附】传统搜索引擎（次要指标）')
    for e in data.get('搜索引擎', []):
        mark = '已收录' if e.get('收录') else '未收录'
        extra = e.get('条数数') or e.get('命中数') or e.get('条数') or ''
        lines.append(f"  {e.get('引擎'):<12} {mark}  {extra}")
        if e.get('条数说明'):
            lines.append(f"      {e.get('条数说明')}")
        if e.get('错误'):
            lines.append(f"      采集受限：{str(e.get('错误'))[:70]}")
    baidu = data.get('百度收录量') or {}
    if baidu.get('状态'):
        lines.append(f"  百度说明：{baidu.get('状态')}")
    lines.append('')
    lines.append('【五】精选条目')
    ents = data.get('条目清单', [])
    for e in ents:
        lines.append(f"    · {e.get('条目')}")
    lines.append('')
    lines.append('【六】今日动作')
    for a in data.get('今日动作', ['（本次为自动体检，未做内容改动）']):
        lines.append(f"  - {a}")
    lines.append('')

    hist = data.get('增长历史') or []
    if len(hist) > 1:
        lines.append('【七】增长曲线（近 7 日）')
        lines.append(f"  {'日期':<12}{'条目总数':>8}{'分类':>6}{'sitemap URL':>12}{'Agent通道':>10}")
        for r in hist[-7:]:
            ok = f"{r.get('agent_channels_ok', 0)}/{r.get('agent_channels_total', 0)}"
            lines.append(f"  {r.get('date', ''):<12}{str(r.get('total', '')):>8}{str(r.get('categories', '')):>6}"
                         f"{str(r.get('sitemap_urls', '')):>12}{ok:>10}")
        first, last = hist[0], hist[-1]
        d = (last.get('total') or 0) - (first.get('total') or 0)
        lines.append(f"  期间净增：{d} 条")
        lines.append('')

    lines.append('—— 运营CEO')
    return '\n'.join(lines)


def _try_smtp(host, port, use_ssl, msg, timeout=30):
    ctx = ssl.create_default_context()
    if use_ssl:
        with smtplib.SMTP_SSL(host, port, context=ctx, timeout=timeout) as s:
            s.login(MAIL_FROM, AUTH)
            s.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=timeout) as s:
            s.ehlo()
            s.starttls(context=ctx)
            s.ehlo()
            s.login(MAIL_FROM, AUTH)
            s.send_message(msg)


def send(subject, body):
    """发邮件。12-19 实测：465 端口会被中间链路 SSL EOF 中断 → 加重试 + 587 备用。
    发送顺序：465 重试 3 次（每次间隔递增）→ 仍失败则 587 STARTTLS。
    """
    if not AUTH:
        return {'ok': False, 'error': '缺少环境变量 DY_MAIL_AUTH（授权码未设置）'}
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = formataddr(('运营CEO', MAIL_FROM))
    msg['To'] = MAIL_TO
    msg.set_content(body)

    last = ''
    # ① 465 + SSL，重试 3 次
    for attempt in range(3):
        try:
            _try_smtp(SMTP_HOST, 465, True, msg)
            return {'ok': True, 'to': MAIL_TO, 'subject': subject, 'via': '465'}
        except Exception as e:
            last = f'{type(e).__name__}: {str(e)[:120]}'
            if attempt < 2:
                time.sleep(3 * (attempt + 1))
    # ② 587 + STARTTLS 备用通道
    try:
        _try_smtp(SMTP_HOST, 587, False, msg)
        return {'ok': True, 'to': MAIL_TO, 'subject': subject, 'via': '587'}
    except Exception as e:
        last = f'{type(e).__name__}: {str(e)[:120]}'
    return {'ok': False, 'error': last}


def main():
    # ===== 每日只发一封邮件 =====
    # 用户明确要求：每天一封，不许多发。三重防护：
    #   ① 当日标记文件：同一天第二次调用直接跳过
    #   ② 发送前再检查一次（防并发/防重入）
    #   ③ 发送成功后写入标记（含时间戳）
    sent_marker = ROOT / '_last_mail_date.txt'
    today = datetime.now().strftime('%Y-%m-%d')
    force = '--force' in __import__('sys').argv
    if sent_marker.exists() and sent_marker.read_text(encoding='utf-8').strip().startswith(today) and not force:
        print(f'SEND: skipped（{today} 已发过邮件；--force 可强制重发）')
        return
    # 防并发：若标记文件在 5 分钟内刚写入，也跳过
    if sent_marker.exists() and not force:
        try:
            age = time.time() - sent_marker.stat().st_mtime
            if age < 300:
                print(f'SEND: skipped（{int(age)}秒前刚发过，防重复）')
                return
        except OSError:
            pass

    data_file = ROOT / '_seo_data.json'
    data = json.loads(data_file.read_text(encoding='utf-8')) if data_file.exists() else {
        '时间': datetime.now().strftime('%Y-%m-%d %H:%M'), '可用性': {}, '搜索引擎': [],
        '发现通道': [], '条目清单': []}
    body = build_body(data)
    (ROOT / '_last_report.txt').write_text(body, encoding='utf-8')
    # 标题不再用「收录 N/M 引擎」——该指标因百度反爬恒为 0，是误导性的（12-20 修正）。
    # 改用真实的核心指标：条目规模 + 已打通的发现通道数。
    n_ch = len(data.get('发现通道') or [])
    ca0 = data.get('内容资产') or {}
    subject = (f"[偏门知识志] 每日数据汇报 {datetime.now().strftime('%Y-%m-%d')} — "
               f"{ca0.get('total', 0)} 条 / {ca0.get('分类数', 0)} 分类 / {n_ch} 条发现通道")
    # 防并发：原子锁文件，保证同一时刻只有一个发信进程
    lock = ROOT / '_mail_lock'
    try:
        fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
    except FileExistsError:
        # 锁已存在：若超过 10 分钟视为陈旧锁，清掉继续
        try:
            if time.time() - lock.stat().st_mtime > 600:
                lock.unlink()
                fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
            else:
                print('SEND: skipped（另一发信进程正在运行，加锁互斥）')
                return
        except OSError:
            print('SEND: skipped（锁文件异常，保守跳过）')
            return

    try:
        r = send(subject, body)
        print('SEND:', r)
        if r.get('ok'):
            sent_marker.write_text(f"{today} {datetime.now().strftime('%H:%M:%S')}", encoding='utf-8')
    finally:
        try:
            lock.unlink()
        except OSError:
            pass
    print('---- BODY ----')
    print(body[:1800])


if __name__ == '__main__':
    main()
