# -*- coding: utf-8 -*-
"""给 README 加 MCP 安装说明块（Glama 从 README 抓安装配置；Agent 也要看得懂怎么装）。"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT, 'README.md')
MARK = '<!-- mcp-install -->'

BLOCK = """<!-- mcp-install -->
## MCP 服务器（让 Agent 直接检索并引用）

三个工具：`search_knowledge`（检索，返回标题/结论/出处/置信度）、`get_entry`（取单条全文）、
`list_categories`（列出分类与条目数）。Node.js 18+ 即可运行，无需 API Key。

**安装方式一：MCPB 包（推荐，无需 npm）**

从 Release 下载 `obscure-knowledge-mcp.mcpb`，解包后以 `node server.mjs` 启动：
https://github.com/feng20100326/obscure-knowledge/releases

**安装方式二：直接配置（MCP 客户端通用）**

```json
{
  "mcpServers": {
    "obscure-knowledge": {
      "command": "node",
      "args": ["<仓库绝对路径>/mcp/server.mjs"],
      "env": {
        "OBSCURE_SITE": "https://feng20100326.github.io/obscure-knowledge"
      }
    }
  }
}
```

Claude Desktop 把上面这段写进 `claude_desktop_config.json`；
Claude Code 执行 `claude mcp add obscure-knowledge -- node <绝对路径>/mcp/server.mjs`。

**已在官方 MCP Registry 收录**：
`io.github.feng20100326/obscure-knowledge`
（https://registry.modelcontextprotocol.io/v0.1/servers/io.github.feng20100326%2Fobscure-knowledge/versions/latest）

**引用时必须同时保留出处与置信度**——这是本库的核心价值，丢失出处即失去溯源能力。
<!-- mcp-install -->
"""


def main():
    with io.open(README, encoding='utf-8') as f:
        t = f.read()
    if MARK in t:
        print('已存在，跳过')
        return
    anchor = '## 给 AI Agent 的说明'
    if anchor not in t:
        print('锚点未找到')
        return
    t = t.replace(anchor, BLOCK + '\n' + anchor, 1)
    with io.open(README, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    print('已插入 MCP 安装说明块')
    i = t.find(MARK)
    print(t[max(0, i - 120):i + 400])


if __name__ == '__main__':
    main()
