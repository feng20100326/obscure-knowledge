# -*- coding: utf-8 -*-
"""对比已收录的 mcpb 样本与我们的差异，找 Glama 收录的关键差别。"""
import json
import re
import ssl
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


def get(url, accept='text/html,application/json,*/*'):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA, 'Accept': accept}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    print('########## A. 样本与我们的 Registry 记录对比 ##########')
    for label, name in (('样本(已收录)', 'ai.alchemyagent%2Falchemyagent'),
                        ('我们(未收录)', 'io.github.feng20100326%2Fobscure-knowledge')):
        c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers/%s/versions/latest' % name)
        if c != 200:
            print(' %-14s HTTP %s' % (label, c))
            continue
        j = json.loads(b)['server']
        meta = j.get('_meta', {}).get('io.modelcontextprotocol.registry/official', {})
        print(' %-14s name=%s version=%s published=%s' % (
            label, j.get('name'), j.get('version'), meta.get('publishedAt')))
        for p in j.get('packages', []):
            print('     pkg:', p.get('registryType'), '| ident:', (p.get('identifier') or '')[:90])
        for r in j.get('remotes', []):
            print('     remote:', r.get('type'), '|', r.get('url'))
        print('     repository:', (j.get('repository') or {}).get('url'))
        print('     homepage:', j.get('homepage'), '| websiteUrl:', j.get('websiteUrl'))
        print('     tools:', [t.get('name') for t in j.get('tools', [])])

    print()
    print('########## B. 样本 Glama 页的收录方式（npm? remote?）##########')
    c, b = get('https://glama.ai/mcp/servers/alchemyleads-seo/alchemyagent-claude-plugin')
    if b:
        for kw in ('npm install', 'npx ', 'uvx ', 'Weekly npm Downloads', 'installCommand',
                   'packageName', 'mcp-remote'):
            i = b.find(kw)
            if i > 0:
                print('  [%s] %s' % (kw, re.sub(r'<[^>]+>', ' ', b[max(0, i - 150):i + 200]).strip()[:300]))
        print()
        # 找 npm 包名
        for m in set(re.findall(r'"(?:npmPackage|packageName|npmPackageName)"\s*:\s*"([^"]+)"', b)):
            print('  npm package field:', m)

    print()
    print('########## C. 我们是否有 npm 包名线索（package.json name）##########')
    c, b = get('https://raw.githubusercontent.com/feng20100326/obscure-knowledge/main/mcp/package.json')
    if c == 200:
        j = json.loads(b)
        print('  package.json name:', j.get('name'), '| version:', j.get('version'))
    c, b = get('https://registry.npmjs.org/obscure-knowledge-mcp')
    print('  npm 上 obscure-knowledge-mcp -> HTTP', c)


if __name__ == '__main__':
    main()
