# -*- coding: utf-8 -*-
"""向 llms.txt 目录提交站点（llmstxt.site）。
12-18 实测：/submit 是纯 HTML 表单，无 Turnstile、无 JS 拦截、无 CSRF → 可直接 POST。

用法：python tools/llmstxt_submit.py [--dry-run]
"""
import ssl
import sys
import urllib.error
import urllib.parse as u
import urllib.request as r

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                    '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
      'Accept': 'text/html,application/xhtml+xml'}
OPENERS = [
    r.build_opener(r.ProxyHandler({}), r.HTTPSHandler(context=CTX)),
    r.build_opener(r.ProxyHandler({'http': 'http://127.0.0.1:7897',
                                   'https': 'http://127.0.0.1:7897'}),
                   r.HTTPSHandler(context=CTX)),
]

SITE = 'https://feng20100326.github.io/obscure-knowledge'

FORM = {
    'product': '偏门知识志 (Obscure Knowledge)',
    'website': SITE + '/',
    'name': 'feng20100326',
    'email': '2194421821@qq.com',
    'llms_txt': SITE + '/llms.txt',
    'llms_full_txt': SITE + '/llms-full.txt',
    'note': ('Chinese-language obscure knowledge base built from Chinese Wikipedia. '
             'Every entry carries its original source (book/chapter/author) and a confidence '
             'level, so LLM answers can cite them. Currently 6454 entries across 501 '
             'categories. Also available as an MCP server with search_knowledge / get_entry / '
             'list_categories tools. Site is Chinese-language (zh-CN).'),
}

ENDPOINTS = ['https://llmstxt.site/submit']


def submit(url, data, timeout=45):
    body = u.urlencode(data).encode('utf-8')
    h = dict(UA)
    h['Content-Type'] = 'application/x-www-form-urlencoded'
    h['Origin'] = 'https://llmstxt.site'
    h['Referer'] = url
    last = ''
    for op in OPENERS:
        try:
            resp = op.open(r.Request(url, data=body, headers=h, method='POST'), timeout=timeout)
            return resp.status, resp.read().decode('utf-8', 'ignore'), resp.geturl()
        except urllib.error.HTTPError as e:
            txt = ''
            try:
                txt = e.read().decode('utf-8', 'ignore')
            except Exception:
                pass
            last = f'HTTP {e.code} {txt[:400]}'
            # 4xx 换个代理再试一次（可能是代理改写导致）
            continue
        except Exception as e:
            last = f'{type(e).__name__}: {str(e)[:120]}'
    return 0, last, ''


def main():
    dry = '--dry-run' in sys.argv
    for ep in ENDPOINTS:
        print(f'=== POST {ep} {"(dry-run)" if dry else ""} ===')
        for k, v in FORM.items():
            print(f'  {k} = {v[:90]}')
        if dry:
            continue
        code, body, final = submit(ep, FORM)
        print(f'  -> status={code} final_url={final}')
        low = body.lower()
        if code == 200:
            import re
            txt = re.sub(r'<[^>]+>', ' ', body)
            txt = re.sub(r'\s+', ' ', txt)
            for kw in ('thank', 'success', 'submitted', 'received', '已提交', 'thanks',
                       'error', 'fail', 'invalid', 'captcha'):
                if kw in low:
                    i = low.find(kw)
                    print(f'  [{kw}] ...{txt[max(0, i - 120):i + 220]}...')
                    break
            else:
                print('  片段:', txt[:400])
        else:
            print('  ', body[:400])


if __name__ == '__main__':
    main()
