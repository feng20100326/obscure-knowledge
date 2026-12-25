# -*- coding: utf-8 -*-
"""验证关键假设：已收录样本的 GitHub Release 是否都带 server.json 资产。

线索：0Xflacko/justclip-mcp（Glama 已收录，26 工具）的 Release 资产含 server.json，
而我们的 Release 只有 .mcpb。Glama 可能靠 release 里的 server.json 读元数据。
"""
import json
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

SAMPLES = [
    '0Xflacko/justclip-mcp',
    'alchemyleads-seo/alchemyagent-claude-plugin',
    '06ketan/slideshot',
    '0gfoundation/0gm-memory',
    '007-cloud-star/metaworkbench-mcp',
    '0069-Arthur-Contact/Everything-Claude-Skills',
    'punkpeye/awesome-mcp-servers',
]


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, tries=3):
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    import time
    for i in range(tries):
        for o in OPENERS:
            try:
                r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=90)
                return json.loads(r.read().decode())
            except Exception:
                pass
        time.sleep(2 + i * 2)
    return {}


def main():
    tok = gh_token()
    print('%-46s %-10s %-12s %s' % ('repo', '有release', '含server.json', '资产名'))
    for repo in SAMPLES:
        rels = api('/repos/%s/releases?per_page=5' % repo, tok)
        if not isinstance(rels, list) or not rels:
            print('%-46s %-10s %-12s %s' % (repo[:46], '无', '-', '-'))
            continue
        names = []
        has_sj = False
        for r in rels:
            for a in (r.get('assets') or []):
                names.append(a.get('name'))
                if a.get('name') == 'server.json':
                    has_sj = True
        print('%-46s %-10s %-12s %s' % (repo[:46], '是', '是' if has_sj else '否',
                                         ', '.join(names[:5])[:60]))

    print()
    print('########## 我们的 Release ##########')
    rels = api('/repos/feng20100326/obscure-knowledge/releases', tok)
    if isinstance(rels, list):
        for r in rels:
            print('  tag:', r.get('tag_name'), '| assets:',
                  [a.get('name') for a in (r.get('assets') or [])])


if __name__ == '__main__':
    main()
