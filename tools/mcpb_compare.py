# -*- coding: utf-8 -*-
"""对比我们与已收录样本的 MCPB 包结构（Glama 可能要实际解析包来提取工具）。

样本：0Xflacko/justclip-mcp（mcpb，Glama 已收录，26 个工具）
我们：feng20100326/obscure-knowledge（mcpb，3 个工具，未收录）
"""
import json
import os
import ssl
import subprocess
import urllib.request as u
import urllib.error
import zipfile
import io as _io

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, tries=3):
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    import time
    for i in range(tries):
        for o in OPENERS:
            try:
                r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=90)
                return json.loads(r.read().decode())
            except Exception:
                pass
        time.sleep(3)
    return {}


def get_bytes(url, tok=None):
    h = {'User-Agent': UA}
    if tok:
        h['Authorization'] = 'Bearer ' + tok
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers=h), timeout=120)
            return r.getcode(), r.read()
        except Exception:
            pass
    return None, b''


def dump_mcpb(label, data):
    print('=' * 60)
    print(label, '大小', len(data))
    try:
        z = zipfile.ZipFile(_io.BytesIO(data))
        print('  zip 条目:', z.namelist())
        if 'manifest.json' in z.namelist():
            m = json.loads(z.read('manifest.json'))
            print('  manifest 顶层键:', sorted(m.keys()))
            for k in ('manifest_version', 'name', 'display_name', 'version', 'server'):
                if k in m:
                    print('   ', k, '=', json.dumps(m[k], ensure_ascii=False)[:300])
            tools = m.get('tools') or []
            print('  tools 数:', len(tools))
            for t in tools[:4]:
                print('    -', json.dumps(t, ensure_ascii=False)[:160])
    except Exception as e:
        print('  不是 zip:', e)


def main():
    tok = gh_token()
    print('########## A. 我们的 MCPB ##########')
    p = os.path.join(ROOT, 'dist', 'obscure-knowledge-mcp.mcpb')
    if os.path.exists(p):
        with open(p, 'rb') as f:
            dump_mcpb('我们的 MCPB', f.read())
    else:
        print('  本地无构建产物')

    print()
    print('########## B. 样本 0Xflacko/justclip-mcp 的 releases ##########')
    rels = api('/repos/0Xflacko/justclip-mcp/releases', tok)
    if isinstance(rels, list) and rels:
        for r in rels[:3]:
            print('  tag:', r.get('tag_name'))
            for a in (r.get('assets') or []):
                print('    asset:', a.get('name'), a.get('size'),
                      a.get('browser_download_url'))
                if a.get('name', '').endswith('.mcpb'):
                    c, data = get_bytes(a['browser_download_url'])
                    if c == 200:
                        dump_mcpb('  样本 MCPB', data)
    else:
        print('  无 releases')

    print()
    print('########## C. 样本仓库的 manifest / package 结构 ##########')
    for f in ('manifest.json', 'package.json', 'server.json', 'mcp.json'):
        c, b = get_bytes('https://raw.githubusercontent.com/0Xflacko/justclip-mcp/main/' + f)
        if c == 200:
            print('  --- %s ---' % f)
            print('  ', b.decode('utf-8', 'ignore')[:700].replace('\n', '\n  '))


if __name__ == '__main__':
    main()
