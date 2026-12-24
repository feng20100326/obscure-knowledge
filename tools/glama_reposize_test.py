# -*- coding: utf-8 -*-
"""验证假设：Glama 收录是否受仓库规模限制。

线索：已收录样本仓库只有 19-27 个文件；我们仓库有 34351 个（static/ 下每个条目一个 JSON）。
Glama 爬虫若用 GitHub API 列举文件，会被分页/速率限制卡住。

方法：统计已收录 vs 未收录样本的「文件数」与「仓库体积」，看是否存在阈值。
"""
import json
import ssl
import subprocess
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]

KNOWN = {
    '007-cloud-star/metaworkbench-mcp': True,
    '00Para/noid-ai-wallet': True,
    '000safah000-ai/BlackHawkMCP': False,
    '0design/ai-native-design-framework': False,
    '06ketan/medium-ops': True,
    '06ketan/slideshot': True,
    '076923/vecscope': True,
    '0Mattias/bettermemory': True,
    '0bkevin/cinve': True,
    '0gfoundation/0gm-memory': True,
    '0Xflacko/justclip-mcp': True,
    'alchemyleads-seo/alchemyagent-claude-plugin': True,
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
            r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=120)
            return json.loads(r.read().decode())
        except Exception:
            pass
    return {}


def main():
    tok = gh_token()
    print('%-46s %-6s %-9s %-10s %s' % ('repo', '收录', 'size(KB)', '文件数', 'tree状态'))
    rows = []
    for repo, indexed in KNOWN.items():
        info = api('/repos/%s' % repo, tok)
        size = info.get('size', -1) if info else -1
        tree = api('/repos/%s/git/trees/HEAD?recursive=1' % repo, tok)
        if 'tree' in tree:
            n = len(tree['tree'])
            trunc = tree.get('truncated', False)
            st = '完整' if not trunc else '**被截断**'
        else:
            n = -1
            st = '取不到(%s)' % str(tree)[:40]
        rows.append((repo, indexed, size, n))
        print('%-46s %-6s %-9s %-10s %s' % (repo[:46], 'Y' if indexed else '-',
                                             size, n, st))

    print()
    idx_sizes = [r[2] for r in rows if r[1] and r[2] >= 0]
    idx_files = [r[3] for r in rows if r[1] and r[3] >= 0]
    no_sizes = [r[2] for r in rows if not r[1] and r[2] >= 0]
    no_files = [r[3] for r in rows if not r[1] and r[3] >= 0]
    print('  收录组 size: %s ~ %s KB' % (min(idx_sizes), max(idx_sizes)))
    print('  收录组 文件数: %s ~ %s' % (min(idx_files), max(idx_files)))
    if no_sizes:
        print('  未收录组 size: %s ~ %s KB' % (min(no_sizes), max(no_sizes)))
    if no_files:
        print('  未收录组 文件数: %s ~ %s' % (min(no_files), max(no_files)))


if __name__ == '__main__':
    main()
