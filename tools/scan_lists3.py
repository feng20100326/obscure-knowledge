# -*- coding: utf-8 -*-
"""发现「不要求 Glama backlink」的 MCP 列表目标（12-26 新增自动发现版）。

原来的 scan_lists2.py 候选是手写死的 8 个，已经全部试过一轮：
  appcypher / wong2 → pulls 端点 404（禁用 PR）
  varunon9 / mattshumer / Tsumugi → 仓库 404
  punkpeye → 需 Glama backlink（PR 在途 #24064）
  TensorBlock → ✅ 已合并（PR #12422）
  yamadashy/repomix-mcp → 不是列表
本脚本改为**用 GitHub 搜索 API 自动发现候选**，再逐个验证：
  ① pulls 端点可用（禁用 PR 的仓库会整体 404）
  ② CONTRIBUTING/README 不要求 Glama backlink
  ③ 我们尚未对其提过 PR
只读，不做任何提交。
"""
import json
import re
import ssl
import subprocess
import urllib.request as u
import urllib.error
from pathlib import Path

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / 'tools' / '_discover_log.json'

# 我们已经提过 PR 的仓库（避免重复）
DONE = {
    'punkpeye/awesome-mcp-servers',
    'TensorBlock/awesome-mcp-servers',
    'thedaviddias/llms-txt-hub',
    'YuzeHao2023/Awesome-MCP-Servers',
}
# 已知不可用
DEAD = {
    'appcypher/awesome-mcp-servers', 'wong2/awesome-mcp-servers',
    'varunon9/awesome-mcp-servers', 'mattshumer/awesome-llm',
    'Tsumugi/awesome-mcp-servers',
}
# 要求 Glama 收录/背书的关键词
BACKLINK_WORDS = ['glama.ai', 'glama ', 'backlink', 'claim your server',
                   'must be listed on glama', 'add your glama']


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
            return r.getcode(), json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, {}
        except Exception:
            pass
    return None, {}


def raw(path, tok):
    h = {'User-Agent': 'dsh', 'Authorization': 'Bearer ' + tok}
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://raw.githubusercontent.com/' + path, headers=h), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, ''
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    if not tok:
        print('NO_TOKEN')
        return

    # ① 自动发现候选
    cands = {}
    for q in ['awesome-mcp-servers', 'awesome mcp servers', 'mcp servers list',
              'awesome-mcp', 'model context protocol awesome']:
        code, j = api('/search/repositories?q=%s&sort=stars&order=desc&per_page=30'
                      % u.quote(q), tok)
        if code != 200:
            continue
        for it in (j.get('items') or []):
            full = it.get('full_name') or ''
            if not full or full in DEAD or full in DONE:
                continue
            if 'awesome' not in full.lower() and 'mcp' not in full.lower():
                continue
            cands[full] = {'stars': it.get('stargazers_count', 0),
                            'desc': (it.get('description') or '')[:110],
                            'pushed': (it.get('pushed_at') or '')[:10],
                            'archived': it.get('archived', False)}

    # ② 补充已知的非 awesome 命名但仍是列表的仓库
    for extra in ['chenyme/mcp-servers', 'mcp-ecosystem/awesome-mcp',
                  'PatrickJS/awesome-mcp', 'cursor/mcp-directory',
                  'modelcontextprotocol/awesome-mcp-servers']:
        if extra not in DEAD and extra not in DONE:
            code, j = api('/repos/' + extra, tok)
            if code == 200:
                cands[extra] = {'stars': j.get('stargazers_count', 0),
                                'desc': (j.get('description') or '')[:110],
                                'pushed': (j.get('pushed_at') or '')[:10],
                                'archived': j.get('archived', False)}

    print('候选 %d 个\n' % len(cands))

    viable = []
    for full, meta in sorted(cands.items(), key=lambda x: -x[1]['stars']):
        if meta['stars'] < 20:
            continue
        # ③ PR 端点可用性（禁用 PR 的仓库 pulls 整体 404）
        pc, pj = api('/repos/%s/pulls?state=all&per_page=100' % full, tok)
        if pc != 200:
            print('  SKIP %-52s stars=%-6s pulls端点=%s（禁用 PR 或不存在）'
                  % (full, meta['stars'], pc))
            continue
        # 我们是否已提过（GitHub 有时返回 list 而不是 dict，兼容两种）
        items = pj if isinstance(pj, list) else (pj.get('items') or [])
        mine = [p for p in (items or [])
                if isinstance(p, dict) and (p.get('user') or {}).get('login') == 'feng20100326']
        # ④ 是否要求 Glama 背书
        cc, contrib = raw('%s/main/CONTRIBUTING.md' % full, tok)
        if cc != 200:
            cc, contrib = raw('%s/master/CONTRIBUTING.md' % full, tok)
        rc, readme = raw('%s/main/README.md' % full, tok)
        if rc != 200:
            rc, readme = raw('%s/master/README.md' % full, tok)
        if not isinstance(contrib, str):
            contrib = ''
        if not isinstance(readme, str):
            readme = ''
        blob = ((contrib or '') + '\n' + (readme or '')).lower()
        hits = [w for w in BACKLINK_WORDS if w in blob]
        if hits:
            print('  SKIP %-52s stars=%-6s 要求Glama背书：%s'
                  % (full, meta['stars'], hits))
            continue
        # ⑤ 是否真的是 MCP server 列表（README 里要能插入条目）
        has_section = bool(re.search(r'(mcp\s*server|model\s*context\s*protocol)', blob))
        entry_count = len(re.findall(r'\]\(https://github\.com/[^)]+\)', readme or ''))
        print('  VIABLE %-50s stars=%-6s 我已提过=%-5s 条目数≈%-4d README含MCP段=%s'
              % (full, meta['stars'], len(mine), entry_count, has_section))
        viable.append({'repo': full, 'stars': meta['stars'], 'desc': meta['desc'],
                       'pushed': meta['pushed'], 'our_prs': len(mine),
                       'entries_approx': entry_count, 'has_mcp_section': has_section,
                       'readme_len': len(readme or '')})

    out = ROOT / 'tools' / '_scan_lists3.json'
    out.write_text(json.dumps({'candidates': len(cands), 'viable': viable},
                               ensure_ascii=False, indent=1), encoding='utf-8')
    print('\n可攻目标 %d 个 -> tools/_scan_lists3.json' % len(viable))


if __name__ == '__main__':
    main()
