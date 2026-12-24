# -*- coding: utf-8 -*-
"""逐项对比「已被 Glama 收录的 mcpb 型样本」与我们的仓库。

样本：0Xflacko/justclip-mcp（mcpb + remote，被收录）
      alchemyleads-seo/alchemyagent-claude-plugin（mcpb + remote，被收录）
我们：feng20100326/obscure-knowledge（mcpb，无 remote，未收录）

重点看 Glama 收录页上的字段差异（工具列表怎么来的）。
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
PAIRS = [
    ('0Xflacko/justclip-mcp', '0Xflacko/justclip-mcp'),
    ('alchemyleads-seo/alchemyagent-claude-plugin', 'alchemyleads-seo/alchemyagent-claude-plugin'),
    ('feng20100326/obscure-knowledge', 'feng20100326/obscure-knowledge'),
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
    print('########## A. Glama 收录页上的工具信息从哪来 ##########')
    for repo, slug in PAIRS:
        c, b = get('https://glama.ai/mcp/servers/' + slug)
        if c != 200:
            print('  %-44s HTTP %s' % (slug, c))
            continue
        tools = set(re.findall(r'/mcp/servers/[^"]+/tools/([a-zA-Z0-9_-]+)', b or ''))
        print('  %-44s HTTP %s  工具数=%d' % (slug[:44], c, len(tools)))
        print('      样例:', list(tools)[:5])

    print()
    print('########## B. 仓库文件结构对比 ##########')
    for repo, slug in PAIRS:
        tree = api('/repos/%s/git/trees/HEAD?recursive=1' % repo, tok)
        paths = [x['path'] for x in tree.get('tree', [])]
        interesting = [p for p in paths if any(k in p.lower() for k in (
            'manifest', 'mcp.json', 'server.json', 'glama.json', 'plugin.json',
            'package.json', 'readme'))]
        print('  %s' % repo)
        print('     总文件 %d，关键文件: %s' % (len(paths), interesting[:12]))

    print()
    print('########## C. 官方 Registry 里我们的记录与样本的差异（tools 字段）##########')
    for nm in ('io.github.feng20100326%2Fobscure-knowledge',
               'ai.alchemyagent%2Falchemyagent',
               'io.github.0Xflacko%2Fjustclip-mcp'):
        c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers/%s/versions/latest' % nm)
        if c != 200:
            print('  %-44s HTTP %s' % (nm[:44], c))
            continue
        s = json.loads(b)['server']
        print('  %s' % nm)
        print('     tools=%s' % ([t.get('name') for t in s.get('tools', [])] or '无'))
        print('     remotes=%s' % ([r.get('url') for r in s.get('remotes', [])] or '无'))
        print('     packages=%s' % [(p.get('registryType'), p.get('identifier', '')[-46:])
                                    for p in s.get('packages', [])])


if __name__ == '__main__':
    main()
