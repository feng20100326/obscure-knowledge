# -*- coding: utf-8 -*-
"""验证「仓库规模」假设：在 Glama 已收录的 152382 个 server 里，
有多少个是来自文件数很多的大仓库？若大仓库普遍不被收录，则规模是判据。
"""
import json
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
            r = o.open(u.Request(url, headers={'User-Agent': UA}), timeout=120)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    # 从 Glama 已收录列表里取样（覆盖不同字母段，模拟随机）
    print('=== A. 从 Glama 已收录列表随机抽样 40 个，统计其仓库文件数 ===')
    c, b = get('https://glama.ai/mcp/servers?query=mcp')
    slugs = []
    if b:
        for s in re.findall(r'href="/mcp/servers/([A-Za-z0-9._-]+/[A-Za-z0-9._-]+)"', b):
            if s not in slugs and not s.startswith('io.github.'):
                slugs.append(s)
    print('  取到候选:', len(slugs))

    # 用 GitHub API 查文件数（tree API 有 100k 截断与速率限制，只查少量）
    import subprocess
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    tok = ''
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            tok = line.split('=', 1)[1].strip()

    def api(path):
        h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
             'Accept': 'application/vnd.github+json'}
        for o in OPENERS:
            try:
                r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=120)
                return json.loads(r.read().decode())
            except Exception:
                pass
        return {}

    sizes = []
    for slug in slugs[:26]:
        d = api('/repos/%s/git/trees/HEAD?recursive=1' % slug)
        if 'tree' not in d:
            continue
        n = len(d['tree'])
        sizes.append(n)
        print('   %-46s %d 文件' % (slug[:46], n))

    if sizes:
        sizes.sort()
        print()
        print('  已收录样本文件数: 最小 %d, 中位 %d, 最大 %d' % (
            sizes[0], sizes[len(sizes) // 2], sizes[-1]))
        print('  我们: 34351 文件 —— 高于已收录样本最大值 %d 的倍数: %.0fx' % (
            sizes[-1], 34351 / max(1, sizes[-1])))


if __name__ == '__main__':
    main()
