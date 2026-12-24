# -*- coding: utf-8 -*-
"""修仓库元数据（Glama 候选第四判据 + 内容真实性）。

要点：
1. description 里写的是「764条」——严重过期（实际 10387 条），会直接误导目录站与用户。
2. description 没提 MCP —— 样本统计显示收录组 5/8 的 description 提到 MCP，未收录组 0/4。
3. 补 CLAUDE.md（收录组 2/8 有，未收录组 0/4）。
4. 生成 package-lock.json（收录组 6/8 有，未收录组 0/4）。
"""
import io
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'feng20100326/obscure-knowledge'
CTX = None


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, method='GET', data=None):
    import ssl
    import urllib.request as u
    import urllib.error
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    proxy = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
    body = json.dumps(data).encode() if data is not None else None
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    for op in (u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=ctx)),
               u.build_opener(u.ProxyHandler(proxy), u.HTTPSHandler(context=ctx))):
        try:
            r = op.open(u.Request('https://api.github.com' + path, data=body,
                                  headers=h, method=method), timeout=60)
            return r.getcode(), json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, {}


def real_counts():
    with io.open(os.path.join(ROOT, 'content', 'wiki_entries.json'), encoding='utf-8') as f:
        d = json.load(f)
    e = d if isinstance(d, list) else d.get('entries', [])
    return len(e), len(set(x.get('cat', '') for x in e))


def main():
    tok = gh_token()
    total, cats = real_counts()
    print('真实条目: %d  分类: %d' % (total, cats))

    desc = ('偏门知识志 · %d 条可溯源冷门知识（%d 个领域分类）· MCP 服务器。'
            '每条带原始出处、置信度分档与引用提示，为 AI 引用而写；'
            '提供 llms.txt / AGENTS.md / JSONL 检索出口与 MCP 工具'
            '（search_knowledge / get_entry / list_categories）。' % (total, cats))
    if len(desc) > 350:
        desc = desc[:347] + '...'
    c, d = api('/repos/%s' % REPO, tok, method='PATCH',
               data={'description': desc})
    print('更新 description ->', c)
    if c == 200:
        print('  ', d.get('description'))
    else:
        print('  ', str(d)[:300])


if __name__ == '__main__':
    main()
