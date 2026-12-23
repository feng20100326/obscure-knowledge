# -*- coding: utf-8 -*-
"""深挖 Glama 收录条件的差异：对比更多已收录样本的仓库，找出我们还缺什么。"""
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

# 从 Glama 搜索页随机取的已收录 server（含中文站，好对照）
SAMPLES = [
    'ChenLiangChong/knowledgeGraph',
    'IcaroMouraDEV/optcg-knowledge-mcp',
    'LaserFocused-ee/ai-docs-mcp',
    'DerDoPhil/crypto-knowledge',
]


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
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    print('########## A. 更多已收录样本的仓库特征 ##########')
    feats = []
    for slug in SAMPLES:
        repo = slug.replace('/', '/', 1)
        tree = api('/repos/%s/git/trees/HEAD' % repo, tok)
        names = [x['path'] for x in tree.get('tree', [])]
        root = sorted(n for n in names if '/' not in n)
        c, rm = raw('%s/HEAD/README.md' % repo, tok)
        has_glama_json = 'glama.json' in root
        has_docker = 'Dockerfile' in root
        has_license = any('LICENSE' in n.upper() for n in root)
        has_pkg = any(n in root for n in ('package.json', 'pyproject.toml', 'Cargo.toml'))
        has_ci = '.github' in root
        npx = bool(re.search(r'\bnpx\s+[a-z0-9@/._-]+', rm or '', re.I))
        uvx = bool(re.search(r'\buvx\s+[a-z0-9@/._-]+', rm or '', re.I))
        install = bool(re.search(r'##\s*Install|安装|npx|uvx', rm or '', re.I))
        feats.append(dict(glama_json=has_glama_json, docker=has_docker, license=has_license,
                          pkg=has_pkg, ci=has_ci, npx=npx, uvx=uvx, install=install))
        print('  %-38s glama.json=%s docker=%s license=%s pkg=%s ci=%s npx=%s uvx=%s' % (
            slug, has_glama_json, has_docker, has_license, has_pkg, has_ci, npx, uvx))

    print()
    print('########## B. 特征统计（哪一项 100%% 都有 = 必需）##########')
    keys = list(feats[0].keys())
    for k in keys:
        cnt = sum(1 for f in feats if f[k])
        print('  %-12s %d/%d' % (k, cnt, len(feats)))

    print()
    print('########## C. 我们仓库的对应特征 ##########')
    tree = api('/repos/feng20100326/obscure-knowledge/git/trees/HEAD', tok)
    names = [x['path'] for x in tree.get('tree', [])]
    root = sorted(n for n in names if '/' not in n)
    print('  根目录:', ', '.join(root))
    c, rm = raw('feng20100326/obscure-knowledge/HEAD/README.md', tok)
    print('  README len=%s npx=%s uvx=%s' % (
        len(rm) if rm else 0,
        bool(re.search(r'\bnpx\s+[a-z0-9@/._-]+', rm or '', re.I)),
        bool(re.search(r'\buvx\s+[a-z0-9@/._-]+', rm or '', re.I))))
    print('  glama.json=%s docker=%s license=%s' % (
        'glama.json' in root,
        'Dockerfile' in root,
        any('LICENSE' in n.upper() for n in root)))

    print()
    print('########## D. 我们的 README 里 MCP 安装段是否够清晰 ##########')
    if rm:
        i = rm.find('mcp-install')
        if i > 0:
            seg = rm[i:i + 1500]
            seg = re.sub(r'<!--.*?-->', '', seg, flags=re.S)
            print(seg[:1200])


if __name__ == '__main__':
    main()
