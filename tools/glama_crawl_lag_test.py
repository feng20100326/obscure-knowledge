# -*- coding: utf-8 -*-
"""决定性检验：Glama 收录是否只是「爬取延迟」？

方法：取已知收录/未收录的样本，比对它们的 GitHub pushed_at（最后一次推送时间）
与 Glama 目录页的 Updated 时间。
若「未收录」的样本 pushed_at 都晚于某个时间点，说明 Glama 只爬到某个时间为止。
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

KNOWN = {
    '007-cloud-star/metaworkbench-mcp': True,
    '00Para/noid-ai-wallet': False,
    '000safah000-ai/blackhawk-mcp': False,
    '0design/aindf': False,
    '0ics-srls/ui-ticket-mcp': False,
    '06ketan/medium-ops': True,
    '06ketan/slideshot': True,
    '06ketan/substack-ops': True,
    '076923/vecscope': True,
    '0Mattias/bettermemory': True,
    '0bkevin/cinve': True,
    '0gfoundation/0gm-memory': True,
    'feng20100326/obscure-knowledge': False,
}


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


def get(url):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA}), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    print('=== Glama 目录页 Updated 时间 ===')
    c, b = get('https://glama.ai/mcp/servers')
    import re
    m = re.search(r'Updated\s*([0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9:]{4,6})', b or '')
    print('  ', m.group(1) if m else '未解析到')

    print()
    print('=== 样本的 pushed_at vs 收录状态 ===')
    print('%-38s %-6s %-22s %-22s' % ('repo', '收录', 'pushed_at', 'created_at'))
    rows = []
    for repo, indexed in KNOWN.items():
        d = api('/repos/%s' % repo, tok)
        if not d:
            continue
        pa = d.get('pushed_at', '')
        ca = d.get('created_at', '')
        rows.append((repo, indexed, pa))
        print('%-38s %-6s %-22s %-22s' % (repo[:38], 'Y' if indexed else '-', pa, ca))

    print()
    idx = sorted([r[2] for r in rows if r[1]])
    noidx = sorted([r[2] for r in rows if not r[1]])
    print('  收录组 pushed_at 范围: %s ~ %s' % (idx[0] if idx else '-', idx[-1] if idx else '-'))
    print('  未收录组 pushed_at 范围: %s ~ %s' % (noidx[0] if noidx else '-', noidx[-1] if noidx else '-'))
    overlap = [x for x in noidx if idx and x > idx[0]]
    print('  未收录组里比收录组最早就还新的:', len(overlap), '个（说明不是纯时间延迟）')
    for o in overlap[:6]:
        print('     ', o, [r[0] for r in rows if r[2] == o and not r[1]])


if __name__ == '__main__':
    main()
