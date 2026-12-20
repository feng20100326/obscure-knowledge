# -*- coding: utf-8 -*-
"""1) 确认 appcypher/awesome-mcp-servers 的真实位置（是否已转移）
   2) 用 m.baidu.com 移动版实测搜索引擎收录真相：是没被收录，还是收录了但搜不到
"""
import json
import re
import ssl
import subprocess
import time
import urllib.parse as up
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler({'http': 'http://127.0.0.1:7897',
                                   'https': 'http://127.0.0.1:7897'}),
                   u.HTTPSHandler(context=CTX)),
]
UA_BROWSER = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
              '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
# m.baidu.com 移动版对 iPhone UA 返回完整 SSR，是团队实测唯一稳定的中文检索通道
UA_MOBILE = ('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 '
              '(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def gh(path, tok):
    for i in range(4):
        for op in OPENERS:
            try:
                r = op.open(u.Request('https://api.github.com' + path, headers={
                    'Authorization': f'Bearer {tok}', 'User-Agent': 'dsh',
                    'Accept': 'application/vnd.github+json'}), timeout=45)
                return json.loads(r.read().decode())
            except Exception:
                pass
        time.sleep(2)
    return {'ERR': 'network'}


def http_get(url, ua=UA_BROWSER, timeout=40):
    for op in OPENERS:
        try:
            r = op.open(u.Request(url, headers={'User-Agent': ua}), timeout=timeout)
            return r.status, r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return 0, ''


def part1_repo_location(tok):
    print('=== 1. appcypher/awesome-mcp-servers 真实位置 ===')
    d = gh('/repos/appcypher/awesome-mcp-servers', tok)
    print('  /repos ->', d.get('full_name') or d.get('ERR'),
          '| fork:', d.get('fork'), '| stars:', d.get('stargazers_count'))
    print('  parent:', (d.get('parent') or {}).get('full_name'),
          '| source:', (d.get('source') or {}).get('full_name'))
    print('  html_url:', d.get('html_url'))
    # 搜索所有同名仓库
    s = gh('/search/repositories?q=awesome-mcp-servers+in:name&sort=stars&per_page=8', tok)
    print('\n  搜索同名仓库（前 8）:')
    for it in (s.get('items') or [])[:8]:
        print('    %-46s stars=%-6s fork=%s' % (it['full_name'], it['stargazers_count'], it['fork']))
    # 用 html_url 反查真实 owner/repo
    if d.get('html_url'):
        m = re.match(r'https://github\.com/([^/]+)/([^/]+)', d['html_url'])
        if m:
            real = f'{m.group(1)}/{m.group(2)}'
            print('\n  html_url 指向:', real)
            t = gh(f'/repos/{real}/pulls?state=all&per_page=3', tok)
            print('  pulls 端点:', 'ERR/空' if isinstance(t, dict) else f'OK {len(t)} 条')
            f = gh(f'/repos/{real}/forks?per_page=3', tok)
            if isinstance(f, list):
                for x in f:
                    print('  fork:', x.get('full_name'), '| pushed:', x.get('pushed_at'))


def part2_search_index():
    print('\n=== 2. 搜索引擎收录真相（m.baidu.com 移动版）===')
    site = 'feng20100326.github.io/obscure-knowledge'
    queries = [
        ('site:约束域名', f'site:{site}'),
        ('站点全名', '偏门知识志'),
        ('仓库名', 'feng20100326 obscure-knowledge'),
        ('条目名', '偏门知识志 冷门知识'),
    ]
    for label, q in queries:
        st, body = http_get('https://m.baidu.com/s?word=' + up.quote(q), UA_MOBILE)
        if st != 200:
            print('  [%s] HTTP %s' % (label, st))
            continue
        # 解析结果条目与命中标记
        hits = body.count(site)
        has_site = 'obscure-knowledge' in body
        # 提取结果标题
        titles = re.findall(r'<h3[^>]*>(.*?)</h3>', body, re.S)
        ts = [re.sub(r'<[^>]+>', '', t).strip()[:60] for t in titles[:4]]
        # 是否有"没有找到"
        empty = ('没有找到' in body) or ('抱歉' in body and '没有' in body)
        print('  [%s] HTTP %s | 域名命中 %d 次 | 提及站点名: %s | 疑似空结果: %s'
              % (label, st, hits, has_site, empty))
        for t in ts:
            if t:
                print('      ·', t)
        time.sleep(1)


def main():
    tok = gh_token()
    part1_repo_location(tok)
    part2_search_index()


if __name__ == '__main__':
    main()
