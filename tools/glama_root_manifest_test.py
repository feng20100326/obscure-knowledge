# -*- coding: utf-8 -*-
"""实证 Glama 收录的第二个判据：根目录是否有语言清单文件
（package.json / pyproject.toml / Cargo.toml / setup.py / go.mod）。

方法：从 Glama 目录页抓一批已收录 repo slug，逐个查 GitHub 根目录，
统计「根目录有语言清单」的比例；再查几个 Registry 里有但 Glama 没有的样本做对照。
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
MANIFESTS = ('package.json', 'pyproject.toml', 'Cargo.toml', 'setup.py',
             'go.mod', 'requirements.txt', 'pom.xml', 'build.gradle', 'composer.json')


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
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def slugs_from_glama(query, limit=12):
    c, b = get('https://glama.ai/mcp/servers?query=' + query.replace(' ', '+'))
    if c != 200:
        return []
    out = []
    for s in re.findall(r'href="/mcp/servers/([A-Za-z0-9._-]+/[A-Za-z0-9._-]+)"', b):
        if s not in out and not s.startswith('io.github.'):
            out.append(s)
        if len(out) >= limit:
            break
    return out


def root_files(repo, tok):
    tree = api('/repos/%s/git/trees/HEAD' % repo, tok)
    return [x['path'] for x in tree.get('tree', []) if '/' not in x['path']]


def main():
    tok = gh_token()
    print('########## A. Glama 已收录仓库：根目录语言清单命中率 ##########')
    total = has = 0
    detail = []
    for q in ('mcp', 'search', 'knowledge', 'docs', 'api'):
        for slug in slugs_from_glama(q, 8):
            if slug in [d[0] for d in detail]:
                continue
            rf = root_files(slug, tok)
            if not rf:
                continue
            m = [f for f in rf if f in MANIFESTS]
            total += 1
            if m:
                has += 1
            detail.append((slug, m, [f for f in rf if f.lower().startswith('glama')]))
            if total >= 16:
                break
        if total >= 16:
            break
    for slug, m, g in detail:
        print('  %-42s 语言清单=%s glama文件=%s' % (slug, m or '无', g or '无'))
    print('  → 命中率 %d/%d' % (has, total))

    print()
    print('########## B. 对照：官方 Registry 里有、但 Glama 没收录的 ##########')
    c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github&limit=40')
    miss = []
    if b:
        j = json.loads(b)
        for s in j.get('servers', []):
            srv = s.get('server', {})
            nm = srv.get('name', '')
            if not nm.startswith('io.github.'):
                continue
            short = nm[len('io.github.'):]
            cc, bb = get('https://glama.ai/mcp/servers/' + short)
            if cc == 200 and 'not listed on Glama' not in (bb or ''):
                mm = re.search(r'<title>(.*?)</title>', bb or '', re.S)
                title = mm.group(1) if mm else ''
                if 'by ' in title:      # 真正的 server 独立页
                    continue
            rf = root_files(short, tok)
            m = [f for f in rf if f in MANIFESTS]
            miss.append((short, m))
            if len(miss) >= 8:
                break
    for slug, m in miss:
        print('  %-42s 根目录语言清单=%s' % (slug, m or '无'))

    print()
    print('########## C. 我们仓库 ##########')
    rf = root_files('feng20100326/obscure-knowledge', tok)
    print('  根目录:', ', '.join(sorted(rf)))
    print('  语言清单:', [f for f in rf if f in MANIFESTS] or '无（只在 mcp/ 子目录）')


if __name__ == '__main__':
    main()
