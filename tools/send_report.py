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
    lines.append('【一】站点可用性')
    lines.append(f"  首页 HTTP {av.get('首页')}  |  sitemap HTTP {av.get('sitemap')}"
                 f"（{av.get('sitemap_urls')} 个URL）  |  API HTTP {av.get('api')}"
                 f"  |  llms.txt HTTP {av.get('llms.txt')}")
    lines.append(f"  条目页实际可达：{av.get('条目页可达')} 个")
    lines.append('')
    lines.append('【二】搜索引擎收录')
    for e in data.get('搜索引擎', []):
        mark = '✅已收录' if e.get('收录') else '⏳未收录'
        extra = e.get('条数数') or e.get('命中数') or e.get('条数') or ''
        lines.append(f"  {e.get('引擎'):<12} {mark}  {extra}")
    bd = data.get('百度收录量', {})
    if bd.get('收录量提示'):
        lines.append(f"  百度收录量提示：{bd['收录量提示']}")
    lines.append('')
    lines.append('【三】内容资产')
    ents = data.get('条目清单', [])
    lines.append(f"  在库条目：{len(ents)}+ 条（完整清单见站内 /api/knowledge.json）")
    for e in ents:
        lines.append(f"    · {e.get('条目')}")
    lines.append('')
    lines.append('【四】今日动作')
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
