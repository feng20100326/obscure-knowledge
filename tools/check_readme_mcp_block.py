# -*- coding: utf-8 -*-
"""验证 README 里的 MCP 安装块位置与格式（Glama 从这里解析安装配置）。"""
import io
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RM = os.path.join(ROOT, 'README.md')

FENCE = '```'


def main():
    with io.open(RM, encoding='utf-8') as f:
        t = f.read()
    print('README 总长:', len(t))
    print('分类索引起点:', t.find('## 分类索引'))
    print('MCP 安装段起点:', t.find('## MCP 服务器'))
    print('Glama 链接:', 'glama.ai/mcp/servers/feng20100326/obscure-knowledge' in t)
    print('Registry 链接:', 'registry.modelcontextprotocol.io' in t)

    pat = FENCE + 'json\n(.*?)' + FENCE
    blocks = list(re.finditer(pat, t, re.S))
    print()
    print('json 代码块数:', len(blocks))
    for k, m in enumerate(blocks[:3]):
        content = m.group(1)
        try:
            json.loads(content)
            ok = 'OK'
        except Exception as e:
            ok = 'ERR ' + str(e)[:70]
        print('  块%d 位置=%d 合法JSON=%s 含mcpServers=%s' % (
            k, m.start(), ok, 'mcpServers' in content))
        print('      ', content.strip()[:220].replace('\n', ' '))

    print()
    print('--- README 前 1400 字 ---')
    print(t[:1400])


if __name__ == '__main__':
    main()
