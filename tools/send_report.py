# -*- coding: utf-8 -*-
"""每日邮件汇报：QQ邮箱 SMTP（授权码从环境变量 DY_MAIL_AUTH 读取，不落库不入仓）
用法：python send_report.py [数据文件]
"""
import os
import json
import smtplib
import ssl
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
    if ca:
        lines.append(f"  条目总数：{ca.get('total')}（唯一标题 {ca.get('唯一标题')}，必须相等）")
        lines.append(f"  领域分类：{ca.get('分类数')}")
        lines.append(f"  置信度分布：{ca.get('置信度分布', '')}")
        lines.append(f"  sitemap URL：{ca.get('sitemap_urls')}  |  llms-full 分册：{ca.get('llms_full_分册')}")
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
    lines.append('【四】搜索引擎收录（次要指标）')
    for e in data.get('搜索引擎', []):
        mark = '已收录' if e.get('收录') else '未收录'
        extra = e.get('条数数') or e.get('命中数') or e.get('条数') or ''
        lines.append(f"  {e.get('引擎'):<12} {mark}  {extra}")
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
    lines.append('—— 运营CEO')
    return '\n'.join(lines)


def send(subject, body):
    if not AUTH:
        return {'ok': False, 'error': '缺少环境变量 DY_MAIL_AUTH（授权码未设置）'}
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = formataddr(('运营CEO', MAIL_FROM))
    msg['To'] = MAIL_TO
    msg.set_content(body)
    try:
        ctx = ssl.create_default_context()
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ctx, timeout=30) as s:
            s.login(MAIL_FROM, AUTH)
            s.send_message(msg)
        return {'ok': True, 'to': MAIL_TO, 'subject': subject}
    except Exception as e:
        return {'ok': False, 'error': f'{type(e).__name__}: {str(e)[:120]}'}


def main():
    data_file = ROOT / '_seo_data.json'
    data = json.loads(data_file.read_text(encoding='utf-8')) if data_file.exists() else {
        '时间': datetime.now().strftime('%Y-%m-%d %H:%M'), '可用性': {}, '搜索引擎': [], '条目清单': []}
    body = build_body(data)
    (ROOT / '_last_report.txt').write_text(body, encoding='utf-8')
    subject = f"[偏门知识志] 每日数据汇报 {datetime.now().strftime('%Y-%m-%d')} — 收录{sum(1 for e in data.get('搜索引擎',[]) if e.get('收录'))}/{len(data.get('搜索引擎',[]))}引擎"
    r = send(subject, body)
    print('SEND:', r)
    print('---- BODY ----')
    print(body[:1800])


if __name__ == '__main__':
    main()
