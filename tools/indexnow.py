# -*- coding: utf-8 -*-
"""IndexNow 推送：部署后立即通知搜索引擎抓取新/更新的 URL
IndexNow 是开放协议，Bing/百度/搜狗/360/Yandex 均已支持，key 以明文文件托管在站点根目录（公开、非敏感）。
用法：python indexnow.py [site_urls...]，不带参数则推送 sitemap 中全部 URL
"""
import json
import os
import ssl
import time
import urllib.request as u
from pathlib import Path
from datetime import datetime

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
STATIC = ROOT / 'static'
SITE = 'https://feng20100326.github.io/obscure-knowledge'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
OPENER = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))
# 12-15 代理兜底：本机到 GitHub/Bing 的链路会断，直连失败时依次尝试代理端口
_PROXIES = ['127.0.0.1:7897', '127.0.0.1:7890']
OPENERS = [OPENER] + [u.build_opener(
    u.ProxyHandler({'http': f'http://{_p}', 'https': f'http://{_p}'}),
    u.HTTPSHandler(context=CTX)) for _p in _PROXIES]


def open_any(req, timeout=30):
    """依次尝试直连与各代理端口"""
    last = None
    for _op in OPENERS:
        try:
            return _op.open(req, timeout=timeout)
        except Exception as e:
            last = e
    raise last if last else RuntimeError('no opener')

ENDPOINTS = [
    'https://api.indexnow.org/indexnow',
    'https://www.bing.com/indexnow',
    'https://api.bing.com/indexnow',
    'https://cn.bing.com/indexnow',
]


def get_key():
    """key 存于站点根目录的 {key}.txt（首次生成）"""
    for f in STATIC.glob('*.txt'):
        if f.name != 'llms.txt' and f.name != 'robots.txt':
            k = f.read_text(encoding='utf-8').strip()
            if len(k) >= 8:
                return k, f
    k = os.urandom(16).hex()
    f = STATIC / f'{k}.txt'
    f.write_text(k, encoding='utf-8')
    return k, f


def sitemap_urls():
    """读 sitemap：可能是 sitemapindex（分片），需展开所有分片"""
    import re
    urls = []
    idx = (STATIC / 'sitemap.xml')
    if idx.exists():
        txt = idx.read_text(encoding='utf-8')
        shards = re.findall(r'<sitemap>\s*<loc>(.*?)</loc>', txt, re.S)
        if shards:
            for sh in shards:
                name = sh.rstrip('/').split('/')[-1]
                f = STATIC / name
                if f.exists():
                    urls += re.findall(r'<loc>(.*?)</loc>', f.read_text(encoding='utf-8'))
        else:
            urls = re.findall(r'<loc>(.*?)</loc>', txt)
    if not urls:
        # 兜底：直接扫描条目与分类页
        urls = [SITE + '/']
        urls += [SITE + '/entries/' + f.name for f in (STATIC / 'entries').glob('*.html')]
        urls += [SITE + '/by-cat/' + f.name for f in (STATIC / 'by-cat').glob('*.html')]
    return list(dict.fromkeys(urls))


MAX_BATCH = 10000   # IndexNow 规范：单次 urlList 最多 10000 条


def push(urls, key):
    """提交 URL。**必须分批**：12-14 实测，URL 达 10569 条时单次提交会被拒
    （400 InvalidRequestParameters / Invalid request），规范上限是每次 10000 条。"""
    batches = [urls[i:i + MAX_BATCH] for i in range(0, len(urls), MAX_BATCH)]
    results = []
    for bi, batch in enumerate(batches):
        body = json.dumps({
            'host': 'feng20100326.github.io',
            'key': key,
            'keyLocation': f'{SITE}/{key}.txt',
            'urlList': batch,
        }).encode('utf-8')
        for ep in ENDPOINTS:
            try:
                req = u.Request(ep, data=body, method='POST',
                                headers={'Content-Type': 'application/json; charset=utf-8',
                                         'User-Agent': 'IndexNowBot/1.0'})
                r = open_any(req, timeout=30)
                results.append((ep, r.status, f'ok batch{bi+1}/{len(batches)}'))
            except u.HTTPError as e:
                results.append((ep, e.code, (e.read().decode('utf-8', 'ignore') or '')[:120]))
            except Exception as e:
                results.append((ep, 0, f'{type(e).__name__}'))
            time.sleep(0.3)
    return results


def main():
    key, kf = get_key()
    urls = sitemap_urls()
    print(f'IndexNow key={key} (文件 {kf.name})')
    print(f'待推送 {len(urls)} 个 URL')
    res = push(urls, key)
    for ep, code, msg in res:
        print(f'  {ep:42s} -> {code} {msg}')
    ok = sum(1 for _, c, _ in res if c in (200, 202))
    print(f'成功 {ok}/{len(res)} 端点')

    # 提交记录：收录进度需要可追踪，否则只能靠搜索引擎侧猜测
    log = ROOT / '_indexnow_log.json'
    hist = []
    if log.exists():
        try:
            hist = json.loads(log.read_text(encoding='utf-8'))
        except Exception:
            hist = []
    hist.append({
        'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'urls': len(urls),
        'ok_endpoints': ok,
        'total_endpoints': len(res),
        'results': [{'endpoint': ep, 'code': c} for ep, c, _ in res],
    })
    hist = hist[-60:]
    log.write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding='utf-8')
    return ok


if __name__ == '__main__':
    main()
