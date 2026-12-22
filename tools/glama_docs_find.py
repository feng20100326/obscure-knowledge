# -*- coding: utf-8 -*-
"""找 Glama 官方「如何被收录/如何上架」的文档，确认还需要哪些文件或步骤。"""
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
            r = o.open(u.Request(url, headers={'User-Agent': UA}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    print('########## A. Glama 站内搜索「glama.json」相关文档 ##########')
    for url in ('https://glama.ai/mcp/servers?query=glama.json',
                'https://glama.ai/mcp/docs',
                'https://glama.ai/mcp/getting-started',
                'https://glama.ai/mcp/publish',
                'https://glama.ai/mcp/reference/publishing'):
        c, b = get(url)
        if c == 200 and b:
            txt = re.sub(r'<[^>]+>', ' ', b)
            txt = re.sub(r'\s+', ' ', txt)
            low = txt.lower()
            for kw in ('glama.json', 'maintainers', 'how to publish', 'get listed',
                       'submit your', 'add your server', 'listed on glama'):
                i = low.find(kw)
                if i > 0:
                    print('  [%s] %s' % (kw, txt[max(0, i - 260):i + 520].strip()[:760]))
                    print()
                    break

    print('########## B. Glama 页面里 glama.json 的链接（找到规范页）##########')
    c, b = get('https://glama.ai/mcp/servers/06ketan/medium-ops')
    if b:
        for m in set(re.findall(r'href="([^"]*(?:glama\.json|schemas/server)[^"]*)"', b)):
            print('  link:', m)
        for m in set(re.findall(r'"(https://glama\.ai/mcp/schemas/[^"]+)"', b)):
            print('  schema ref:', m)

    print()
    print('########## C. Glama 目录页 Updated 时间的多种解析 ##########')
    c, b = get('https://glama.ai/mcp/servers')
    if b:
        for pat in (r'servers\.\s*Updated\s*([^<]{4,30})',
                    r'Updated[^0-9]{0,10}([0-9]{4}-[0-9]{2}-[0-9]{2}[^<]{0,12})',
                    r'>([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2})<'):
            m = re.search(pat, b)
            if m:
                print('  ', pat[:30], '->', m.group(1).strip())
                break


if __name__ == '__main__':
    main()
