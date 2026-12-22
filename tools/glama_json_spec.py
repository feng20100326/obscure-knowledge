# -*- coding: utf-8 -*-
"""查 glama.json 的内容规范（从已收录样本反推），并确认 Glama 官方文档。"""
import json
import re
import ssl
import subprocess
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


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok):
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=60)
            return json.loads(r.read().decode())
        except Exception:
            pass
    return {}


def raw(path, tok=None):
    h = {'User-Agent': 'dsh'}
    if tok:
        h['Authorization'] = 'Bearer ' + tok
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://raw.githubusercontent.com/' + path, headers=h), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    print('########## A. 各样本的 glama.json 内容 ##########')
    for repo in ('06ketan/medium-ops', '06ketan/slideshot', '00Para/noid-ai-wallet',
                 '007-cloud-star/metaworkbench-mcp'):
        c, b = raw('%s/HEAD/glama.json' % repo, tok)
        print('  --- %s/glama.json (HTTP %s) ---' % (repo, c))
        if c == 200 and b:
            print('   ', b[:1200].replace('\n', '\n    '))
        print()

    print('########## B. Glama 官方文档里 glama.json 的说明 ##########')
    for url in ('https://glama.ai/mcp/glama-json',
                'https://glama.ai/docs/glama.json',
                'https://docs.glama.ai/glama-json',
                'https://glama.ai/mcp/servers/glama.json'):
        c, b = raw(url)
        if c == 200 and b:
            txt = re.sub(r'<[^>]+>', ' ', b)
            txt = re.sub(r'\s+', ' ', txt)
            print('  %s -> %s' % (url, c))
            i = txt.lower().find('glama.json')
            if i > 0:
                print('   ', txt[max(0, i - 200):i + 700].strip()[:900])
            break
    else:
        print('  文档页未找到（走 GitHub 搜索）')

    print()
    print('########## C. 在 GitHub 上搜 glama.json 的使用说明 ##########')
    code = api('/search/code?q=filename:glama.json+glama+in:file&per_page=5', tok)
    items = code.get('items', []) if isinstance(code, dict) else []
    for it in items[:5]:
        print('  ', it['repository']['full_name'], '|', it['path'])


if __name__ == '__main__':
    main()
