# -*- coding: utf-8 -*-
"""深挖 Glama 的主动提交通道：从前端 JS bundle 里找 API 路径与提交函数。"""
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


def get(url):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA}), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    print('########## A. Glama 前端 bundle 里的 API 路径 ##########')
    c, b = get('https://glama.ai/mcp/servers')
    if not b:
        print('  页面拿不到')
        return
    api_paths = set(re.findall(r'"(/api/[a-zA-Z0-9/_.\-{}\[\]]+)"', b))
    rel = sorted(p for p in api_paths if len(p) < 90)
    print('  发现的 api 路径（%d 条，显示前 45）:' % len(rel))
    for p in rel[:45]:
        print('   ', p)

    print()
    print('  含 mcp/server/submit/claim/import 的路径:')
    for p in rel:
        if any(k in p.lower() for k in ('mcp', 'server', 'submit', 'claim', 'import', 'add')):
            print('   *', p)

    print()
    print('########## B. 页面里出现 glama.json 的上下文（收录说明）##########')
    for m in re.finditer(r'glama\.json', b):
        i = m.start()
        seg = re.sub(r'<[^>]+>', ' ', b[max(0, i - 400):i + 400])
        print('  ...', re.sub(r'\s+', ' ', seg).strip()[:600])
        print()
        break

    print('########## C. 找 JS bundle 里的收录逻辑关键词 ##########')
    scripts = set(re.findall(r'src="(/_next/static/[^"]+\.js)"', b)) | \
        set(re.findall(r'"(https?://[^"]*\.js)"', b))
    print('  bundle 数:', len(scripts))
    for s in list(scripts)[:14]:
        url = s if s.startswith('http') else 'https://glama.ai' + s
        cc, bb = get(url)
        if cc != 200 or not bb:
            continue
        if 'glama.json' in bb or 'maintainers' in bb:
            print('  --- 命中 bundle:', s)
            for m in re.finditer(r'glama\.json|maintainers', bb):
                i = m.start()
                print('      ...', bb[max(0, i - 260):i + 260].replace('\n', ' ')[:520])
                print()
                break


if __name__ == '__main__':
    main()
