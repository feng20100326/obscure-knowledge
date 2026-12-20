# -*- coding: utf-8 -*-
"""诊断 m.baidu.com 返回的是真结果页还是反爬页，并实测收录。"""
import re
import ssl
import time
import urllib.parse as up
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler({'http': 'http://127.0.0.1:7897',
                                   'https': 'http://127.0.0.1:7897'}),
                   u.HTTPSHandler(context=CTX)),
]
UA_MOBILE = ('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 '
              '(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
UA_DESKTOP = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
               '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')


def get(url, ua, timeout=40):
    for op in OPENERS:
        try:
            r = op.open(u.Request(url, headers={'User-Agent': ua}), timeout=timeout)
            return r.status, r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return 0, ''


def plain(b):
    t = re.sub(r'<script.*?</script>', ' ', b, flags=re.S)
    t = re.sub(r'<style.*?</style>', ' ', t, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', t)


def main():
    site = 'feng20100326.github.io/obscure-knowledge'
    queries = [
        ('site: 域名', f'site:{site}'),
        ('仓库名', 'feng20100326 obscure-knowledge'),
        ('站点名', '偏门知识志'),
    ]
    for label, q in queries:
        for ua_name, ua in (('移动版', UA_MOBILE), ('桌面版', UA_DESKTOP)):
            st, b = get('https://m.baidu.com/s?word=' + up.quote(q), ua)
            if st != 200:
                print('  [%s/%s] HTTP %s' % (label, ua_name, st))
                continue
            t = plain(b)
            anti = [k for k in ('安全验证', '网络不给力', 'wappass', '请输入验证码',
                                 '百度安全验证') if k in b]
            results = re.findall(r'<h3[^>]*>(.*?)</h3>', b, re.S)
            ts = [re.sub(r'<[^>]+>', '', x).strip()[:55] for x in results[:4]]
            domain_hit = b.count('obscure-knowledge')
            print('  [%s/%s] HTTP %s len=%d | 域名命中 %d | 反爬标记 %s | 结果标题 %d'
                  % (label, ua_name, st, len(b), domain_hit, anti or '无', len(ts)))
            for x in ts:
                if x:
                    print('       ·', x)
            if anti:
                print('       正文片段:', t[:200])
            time.sleep(1)
            break


if __name__ == '__main__':
    main()
