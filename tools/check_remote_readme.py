# -*- coding: utf-8 -*-
"""验证远端 README（GitHub raw，Glama 爬的就是它）是否含 mcpServers 块。"""
import json
import re
import ssl
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
URL = 'https://raw.githubusercontent.com/feng20100326/obscure-knowledge/main/README.md'
FENCE = '```'


def main():
    t = None
    for op in OPENERS:
        try:
            r = op.open(u.Request(URL, headers={'User-Agent': 'dsh'}), timeout=120)
            t = r.read().decode('utf-8', 'ignore')
            break
        except Exception as e:
            print('try failed:', e)
    if t is None:
        print('FETCH FAILED')
        return
    print('远端 README 长度:', len(t))
    print('分类索引起点:', t.find('## 分类索引'))
    print('MCP 安装段起点:', t.find('## MCP 服务器'))
    print('Glama 链接:', 'glama.ai/mcp/servers/feng20100326/obscure-knowledge' in t)
    print('Registry 链接:', 'registry.modelcontextprotocol.io' in t)

    pat = FENCE + 'json\n(.*?)' + FENCE
    blocks = list(re.finditer(pat, t, re.S))
    print('json 代码块数:', len(blocks))
    for b in blocks[:2]:
        content = b.group(1)
        try:
            json.loads(content)
            ok = '合法'
        except Exception as e:
            ok = 'ERR ' + str(e)[:60]
        print('  位置=%d 含mcpServers=%s JSON=%s' % (b.start(), 'mcpServers' in content, ok))
        print('   ', content.strip()[:200].replace('\n', ' '))


if __name__ == '__main__':
    main()
