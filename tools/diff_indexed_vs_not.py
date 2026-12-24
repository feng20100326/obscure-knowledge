# -*- coding: utf-8 -*-
"""精确对比「已收录」与「未收录」的两个样本，找真正的差异。

之前统计里那批未收录样本的 README 长度是 0（读取失败），
说明它们的默认分支可能不是 main，或者 README 路径不同 —— 先纠正这个偏差。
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

INDEXED = ['007-cloud-star/metaworkbench-mcp', '06ketan/slideshot', '0gfoundation/0gm-memory']
NOT_INDEXED = ['000safah000-ai/BlackHawkMCP', '0design/ai-native-design-framework',
               'feng20100326/obscure-knowledge']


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


def main():
    tok = gh_token()
    for group, repos in (('【已收录】', INDEXED), ('【未收录】', NOT_INDEXED)):
        print('=' * 66)
        print(group)
        print('=' * 66)
        for repo in repos:
            info = api('/repos/%s' % repo, tok)
            if not info:
                print('  %s -> 取不到' % repo)
                continue
            db = info.get('default_branch', 'main')
            tree = api('/repos/%s/git/trees/%s?recursive=1' % (repo, db), tok)
            n = len(tree.get('tree', []))
            root = sorted(x['path'] for x in tree.get('tree', []) if '/' not in x['path'])
            # 用 default_branch 正确取 README
            c, rm = get('https://raw.githubusercontent.com/%s/%s/README.md' % (repo, db))
            print('  %s' % repo)
            print('     默认分支=%s 文件数=%d README=%d' % (db, n, len(rm) if c == 200 else -1))
            print('     根目录: %s' % ', '.join(root[:12]))
            if rm:
                print('     mcpServers=%s npx=%s 安装标题=%s glama链接=%s' % (
                    '"mcpServers"' in rm, bool(re.search(r'\bnpx\s', rm)),
                    bool(re.search(r'#+.*[Ii]nstall', rm)), 'glama.ai' in rm.lower()))
                # 找出 mcpServers 块位置
                i = rm.find('"mcpServers"')
                if i > 0:
                    print('     mcpServers 位置=%d (README长 %d)' % (i, len(rm)))
        print()


if __name__ == '__main__':
    main()
