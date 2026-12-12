# -*- coding: utf-8 -*-
"""百度 URL 主动提交（需要站长平台 token）
用法：python baidu_submit.py <token>
token 获取路径（需百度账号，手机号注册）：
  1) 登录 https://ziyuan.baidu.com
  2) 添加站点 https://feng20100326.github.io/obscure-knowledge
  3) 普通收录 → 提交接口 → 得到 token（形如 abc123def456）
之后本脚本即可全自动提交全部 URL。
"""
import json
import ssl
import sys
import urllib.request as u
from pathlib import Path
import re

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
STATIC = ROOT / 'static'
SITE = 'https://feng20100326.github.io/obscure-knowledge'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
OPENER = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))


def all_urls(limit=None):
    urls = [SITE + '/']
    for f in sorted((STATIC / 'entries').glob('*.html')):
        urls.append(SITE + '/entries/' + f.name)
    for f in sorted((STATIC / 'by-cat').glob('*.html')):
        urls.append(SITE + '/by-cat/' + u.quote(f.name))
    for f in sorted((STATIC / 'md').glob('*.md')):
        urls.append(SITE + '/md/' + f.name)
    return urls[:limit] if limit else urls


def submit(token, urls):
    """百度普通收录接口：每次最多2000条"""
    results = []
    for i in range(0, len(urls), 2000):
        chunk = urls[i:i + 2000]
        body = json.dumps({'site': SITE, 'urls': chunk}).encode('utf-8')
        req = u.Request(f'https://data.zz.baidu.com/urls?site={SITE}&token={token}',
                        data=body, method='POST',
                        headers={'Content-Type': 'application/json',
                                 'User-Agent': 'Mozilla/5.0'})
        try:
            r = OPENER.open(req, timeout=40)
            results.append(('ok', r.read().decode('utf-8', 'ignore')[:300]))
        except u.HTTPError as e:
            results.append((f'HTTP{e.code}', e.read().decode('utf-8', 'ignore')[:300]))
        except Exception as e:
            results.append((type(e).__name__, str(e)[:200]))
    return results


if __name__ == '__main__':
    token = sys.argv[1] if len(sys.argv) > 1 else ''
    if not token:
        # 尝试从本地配置读
        cfg = ROOT / '_baidu_token.txt'
        token = cfg.read_text(encoding='utf-8').strip() if cfg.exists() else ''
    if not token:
        print('NO_TOKEN：请先在百度搜索资源平台添加站点并获取 token，然后 python baidu_submit.py <token>')
        sys.exit(2)
    urls = all_urls()
    print(f'待提交 {len(urls)} 条 URL')
    for st, msg in submit(token, urls):
        print(f'  -> {st}: {msg}')
