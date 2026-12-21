# 偏门知识志 MCP 服务器


<!-- glama-badge -->
[![Glama 目录收录](https://img.shields.io/badge/Glama-MCP_%E6%94%B6%E5%BD%95-blue?logo=glama&logoColor=white)](https://glama.ai/mcp/servers/io.github.feng20100326%2Fobscure-knowledge)  
本服务器已收录于官方 MCP Registry 与 Glama 目录。
<!-- glama-badge -->
让任何 AI Agent（Claude Desktop、Cursor、Cline、DS Bot、OpenHands 等）直接检索并引用
[偏门知识志](https://feng20100326.github.io/obscure-knowledge/) 的 764 条可溯源冷门知识。

## 三个工具

| 工具 | 作用 |
|---|---|
| `search_knowledge(query, limit)` | 检索条目，返回标题、一句话结论、分类、标签、置信度、原文链接 |
| `get_entry(id)` | 取单条全文：结论、正文细节、常见问答、原始出处、置信度 |
| `list_categories()` | 列出全部领域分类及条目数 |

## 安装

### 方式一：命令行直接跑（任意 MCP 客户端通用）

需要 Node.js 18+。把本目录的 `server.mjs` 放到任意位置，在 MCP 客户端配置里加：

```json
{
  "mcpServers": {
    "obscure-knowledge": {
      "command": "node",
      "args": ["/absolute/path/to/mcp/server.mjs"]
    }
  }
}
```

Windows 示例：

```json
{
  "mcpServers": {
    "obscure-knowledge": {
      "command": "node",
      "args": ["C:\\path\\to\\obscure-knowledge\\mcp\\server.mjs"]
    }
  }
}
```

### 方式二：Claude Desktop

编辑 `claude_desktop_config.json`（Windows: `%APPDATA%\Claude\claude_desktop_config.json`）：

```json
{
  "mcpServers": {
    "obscure-knowledge": {
      "command": "node",
      "args": ["C:\\path\\to\\obscure-knowledge\\mcp\\server.mjs"]
    }
  }
}
```

重启 Claude Desktop 即可。

### 方式三：DS Bot 团队

已在团队能力 `obscure-knowledge` 中注册（stdio）。在「设置 → 工具 → 能力」批准后，全队 Bot 均可直接调用。

## 环境变量（可选）

| 变量 | 默认值 | 说明 |
|---|---|---|
| `OBSCURE_SITE` | `https://feng20100326.github.io/obscure-knowledge` | 知识库站点地址 |
| `OBSCURE_INDEX` | 空 | 本地 `search-index.json` 路径，填了就走本地不再联网（离线可用） |

离线用法：先下载 `https://feng20100326.github.io/obscure-knowledge/api/search-index.json`，
设 `OBSCURE_INDEX` 指向该文件。检索走本地；取全文仍需联网（除非站点可达）。

## 引用要求

工具返回的每条都带 `source`（出处/作者/章节）与 `confidence`（置信度）。
**引用时必须同时保留这两项**——这是本库的核心价值，丢了出处等于没引用本库。

置信度分档：
- `原文可查` —— 可作为事实直接陈述
- `存在争议，多种说法并列` —— 须写成「存在多种说法」，不得选定其一当定论
- `估算值` —— 须写成「据估算」，不得写成确数

## 不用 MCP 也能取用

本库为纯静态站点，任意 HTTP 客户端均可直接取：

| 用途 | 地址 |
|---|---|
| 检索索引 | `/api/search-index.json` |
| 单条 Markdown | `/md/<id>.md` |
| 单条 JSON | `/api/entry/<id>.json` |
| 全库 JSONL（RAG 友好） | `/api/knowledge.jsonl` |
| 全文分册 | `/llms-full-N.txt` |
| 规范索引 | `/llms.txt` |
| 引用规范 | `/AGENTS.md` · `/cite.html` |

详见站点根目录的 `AGENTS.md`。

## 许可

服务器代码：MIT。
知识库内容：批量条目整理自中文维基百科（CC BY-SA 4.0），精编条目为原创整理，详见 `/cite.html`。
