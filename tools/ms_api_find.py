# -*- coding: utf-8 -*-
"""找出 ModelScope 真实可用的模型列表接口。

思路：从 modelscope.cn 前端 JS 里找它自己调用的 API 路径。
"""
import re
import ssl
import urllib.request as u
import urllib.error

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'


def get(url, accept='text/html,application/json,*/*'):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA, 'Accept': accept}), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    print('=== A. 试常见 ModelScope API 路径 ===')
    cands = [
        'https://modelscope.cn/api/v1/models/Ming-Image/repo/files?Revision=master&Root=',
        'https://modelscope.cn/api/v1/models?page=1&size=60&Name=Ming',
        'https://modelscope.cn/api/v1/dolphin/models?Name=Ming',
        'https://modelscope.cn/api/v1/search?Search=Ming-Image',
        'https://modelscope.cn/api/v1/models/list?Name=Ming',
        'https://www.modelscope.cn/api/v1/models?Name=Ming-Image&PageSize=30&PageNumber=1',
        'https://modelscope.cn/api/v1/models/Ming-Image',
    ]
    for url in cands:
        c, b = get(url, 'application/json')
        snippet = (b or '')[:110].replace('\n', ' ')
        print('  %-76s -> %s %s' % (url[8:84], c, snippet))

    print()
    print('=== B. 从 modelscope.cn 首页 JS 里找 API 路径 ===')
    c, b = get('https://modelscope.cn/models?name=Ming-Image')
    if b:
        scripts = set(re.findall(r'src="([^"]+\.js)"', b))
        print('  js 数:', len(scripts))
        hits = 0
        for s in list(scripts)[:12]:
            url = s if s.startswith('http') else ('https://modelscope.cn' + s if s.startswith('/') else s)
            cc, bb = get(url, 'application/javascript,*/*')
            if cc != 200 or not bb:
                continue
            for m in set(re.findall(r'["\'](/api/v1/[a-zA-Z0-9/_.-]+)["\']', bb)):
                if any(k in m.lower() for k in ('model', 'search', 'list', 'dolphin')):
                    print('   ', m)
                    hits += 1
            if hits > 14:
                break


if __name__ == '__main__':
    main()
