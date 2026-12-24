# -*- coding: utf-8 -*-
"""在同一批样本里测 glama.json 与收录的相关性（上一轮 16/16 命中的是另一批）。

同时采集其它候选特征：仓库 description 是否提到 MCP、根目录是否有 CLAUDE.md /
package-lock.json / .cursor 等，让相关性统计更可靠。
"""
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

# 上一轮实测的索引结果（Glama 收录 = True/False）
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


def raw(path, tok):
    h = {'User-Agent': 'dsh', 'Authorization': 'Bearer ' + tok}
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://raw.githubusercontent.com/' + path, headers=h), timeout=60)
            return r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return ''


def main():
    tok = gh_token()
    feats = {}
    print('%-38s %-6s %-10s %-8s %-8s %-8s %-10s' % (
        'repo', '收录', 'glama.json', 'lock', 'CLAUDE', 'mcp描述', 'README大小'))
    for repo, indexed in KNOWN.items():
        tree = api('/repos/%s/git/trees/HEAD' % repo, tok)
        root = [x['path'] for x in tree.get('tree', []) if '/' not in x['path']]
        info = api('/repos/%s' % repo, tok)
        desc = info.get('description') or ''
        rm = raw('%s/HEAD/README.md' % repo, tok)
        f = {
            'glama_json': 'glama.json' in root,
            'lock': 'package-lock.json' in root or 'uv.lock' in root or 'poetry.lock' in root,
            'claude_md': 'CLAUDE.md' in root,
            'desc_mcp': 'mcp' in desc.lower(),
            'readme_npx': bool(re.search(r'\bnpx\s', rm)),
            'readme_json_block': '"mcpServers"' in rm,
        }
        feats[repo] = (indexed, f)
        print('%-38s %-6s %-10s %-8s %-8s %-8s %-10d' % (
            repo[:38], 'Y' if indexed else '-', 'Y' if f['glama_json'] else '-',
            'Y' if f['lock'] else '-', 'Y' if f['claude_md'] else '-',
            'Y' if f['desc_mcp'] else '-', len(rm)))

    print()
    print('=== 各特征与收录的相关性（命中收录 / 未收录）===')
    keys = list(next(iter(feats.values()))[1].keys())
    for k in keys:
        pos = sum(1 for idx, f in feats.values() if idx and f[k])
        posall = sum(1 for idx, f in feats.values() if idx)
        neg = sum(1 for idx, f in feats.values() if (not idx) and f[k])
        negall = sum(1 for idx, f in feats.values() if not idx)
        print('  %-20s 收录组 %d/%d 有，未收录组 %d/%d 有' % (k, pos, posall, neg, negall))

    print()
    print('=== 只在收录组出现的特征（可能必要条件）===')
    for k in keys:
        if all(f[k] for idx, f in feats.values() if idx) and not all(
                f[k] for idx, f in feats.values() if not idx):
            print('  ★', k)
    print('=== 只在未收录组出现的特征（可能排除因素）===')
    for k in keys:
        if all(not f[k] for idx, f in feats.values() if idx):
            print('  ☆', k, '（收录组全部没有）')


if __name__ == '__main__':
    main()
