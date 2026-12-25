# -*- coding: utf-8 -*-
"""准备 TensorBlock/awesome-mcp-servers 的 PR：查规范、查重、定位插入点。"""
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
REPO = 'TensorBlock/awesome-mcp-servers'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'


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
            r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=90)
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
            r = o.open(u.Request('https://raw.githubusercontent.com/' + path, headers=h), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    print('########## A. 仓库信息 ##########')
    c, d = api('/repos/%s' % REPO, tok)
    if c != 200:
        print('  取不到', c)
        return
    print('  stars=%s forks=%s default=%s size=%sKB archived=%s' % (
        d.get('stargazers_count'), d.get('forks_count'), d.get('default_branch'),
        d.get('size'), d.get('archived')))
    print('  description:', d.get('description'))
    print('  topics:', d.get('topics'))
    c2, prs = api('/repos/%s/pulls?state=open&per_page=5' % REPO, tok)
    print('  open PRs:', len(prs) if isinstance(prs, list) else prs)

    print()
    print('########## B. 根目录文件 ##########')
    c3, tree = api('/repos/%s/git/trees/HEAD' % REPO, tok)
    print('  ', [x['path'] for x in tree.get('tree', [])])

    print()
    print('########## C. 规范文件 ##########')
    for f in ('CONTRIBUTING.md', '.github/CONTRIBUTING.md', '.github/PULL_REQUEST_TEMPLATE.md',
              'README.md'):
        cc, body = raw('%s/HEAD/%s' % (REPO, f), tok)
        if cc == 200 and body:
            print('  --- %s (%d bytes) ---' % (f, len(body)))
            print('  ', body[:1400].replace('\n', '\n  '))
            print()

    print('########## D. README 结构与查重 ##########')
    cc, rm = raw('%s/HEAD/README.md' % REPO, tok)
    if cc == 200 and rm:
        print('  README 长度:', len(rm))
        for kw in ('obscure', 'feng20100326', '偏门'):
            print('  含 %-14s : %s' % (kw, kw.lower() in rm.lower()))
        lines = rm.split('\n')
        print('  章节:')
        for l in lines:
            if re.match(r'^#{1,3}\s', l):
                print('   ', l[:90])
        # 样例条目
        print('  条目样例:')
        n = 0
        for l in lines:
            if l.strip().startswith('- ['):
                print('   ', l[:170])
                n += 1
                if n >= 5:
                    break


if __name__ == '__main__':
    main()
