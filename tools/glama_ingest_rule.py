# -*- coding: utf-8 -*-
"""反推 Glama 的收录规则：对比已被 Glama 收录的 io.github.* 仓库结构 vs 我们的仓库。"""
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
        except Exception as e:
            err = str(e)
    return None, err


def main():
    print('########## A. Glama 上已收录的 io.github.* 条目长什么样 ##########')
    c, b = get('https://glama.ai/mcp/servers?query=io.github')
    if b:
        # 找条目卡片：slug + 标题 + 描述
        cards = re.findall(r'href="(/mcp/servers/[^"]+)"[^>]*>([^<]{3,80})<', b)
        seen = set()
        n = 0
        for slug, title in cards:
            if 'io.github' in slug and slug not in seen:
                seen.add(slug)
                print('  ', slug, '|', title.strip()[:60])
                n += 1
                if n >= 10:
                    break
        print('  总链接数:', len(set(cards)))

    print()
    print('########## B. 检查一个已收录 io.github.* 仓库的结构 ##########')
    # 用 Registry 里的 io.github.* 且 packages 为空、但 Glama 有页的样本
    c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github&limit=30')
    sample = None
    if b:
        j = json.loads(b)
        for r in j.get('servers', []):
            s = r.get('server', {})
            nm = s.get('name', '')
            if nm.startswith('io.github.') and not s.get('packages'):
                sample = nm
                print('  样本（Registry 无包）:', nm)
                break
    if sample:
        owner_repo = sample.split('/', 1)[1]
        c2, b2 = get('https://raw.githubusercontent.com/%s/main/README.md' % owner_repo)
        print('  仓库 README ->', c2, 'len', len(b2) if b2 else 0)
        if b2:
            for kw in ('server.json', 'mcp', 'MCP', 'install', 'npx', 'uvx'):
                print('    含 %-12s : %s' % (kw, kw in b2))
            # Glama 收录页显示的描述从哪来
            c3, b3 = get('https://glama.ai/mcp/servers/' + owner_repo)
            print('  Glama 页 ->', c3)
            if b3:
                m = re.search(r'<title>(.*?)</title>', b3, re.S)
                print('    title:', m.group(1)[:100] if m else '')

    print()
    print('########## C. 我们仓库里 Glama 可能认的配置文件 ##########')
    for f in ('server.json', 'mcp/server.json', 'README.md', 'package.json', 'mcp/package.json',
              '.mcp.json', 'AGENTS.md'):
        c, b = get('https://raw.githubusercontent.com/feng20100326/obscure-knowledge/main/' + f)
        print('  %-22s -> %s len=%s' % (f, c, len(b) if b else 0))


if __name__ == '__main__':
    main()
