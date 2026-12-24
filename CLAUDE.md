# CLAUDE.md — 给 AI 编码助手的仓库指引

本仓库是「偏门知识志」：一个**可溯源的冷门知识库**，为 AI 引用而写。

## 仓库结构

| 路径 | 内容 |
|---|---|
| `content/wiki_entries.json` | 条目源数据（唯一真相源） |
| `tools/build.py` | **生成** `static/`（站点全量）与 `README.md`、`AGENTS.md` |
| `tools/fetch_wiki.py` | 从中文维基百科抓取冷门条目 |
| `tools/nightly_resume.py` | 夜间流水线：抓取 → 构建 → 推送 → 部署守护 → IndexNow |
| `mcp/` | MCP 服务器（stdio，三个工具） |
| `static/` | 构建产物，**不要手改**，改 `tools/build.py` |
| `CATEGORY_INDEX.md` | 完整分类索引（README 体积受限，故拆出） |

## 铁律：一切生成物都在 build.py 里改

`README.md`、`AGENTS.md`、`static/**` 全部由 `tools/build.py` **整体重写**。
手改会在下一次 build 时消失（2026-12-23 曾因此白干一天）。
**改这些内容必须改 `tools/build.py`。**

## 另一条铁律：README 必须小于 1MB

GitHub contents API 对超过 1MB 的文件返回 `content: ""` 且 `encoding: "none"`，
目录站（Glama 等）读 README 时**什么也拿不到** → 收录不了。
`build.py` 已给分类索引设 900KB 预算，超出部分进 `CATEGORY_INDEX.md`。别把预算调大。

## MCP 服务器

三个工具：`search_knowledge` / `get_entry` / `list_categories`。

- 入口：`mcp/server.mjs`（Node 18+，纯 stdio，无依赖）
- 仓库根 `package.json` 用 workspaces 指向 `mcp/`（目录站靠它识别语言与运行方式）
- 数据来自站点 HTTP 端点；`fetch` 走 `fetchRetry` 包装器（4 次指数退避）——
  直连 GitHub Pages 前 1-2 次请求会 ECONNRESET，不重试会随机失败
- 回归测试：`python tools\test_mcp_server.py`（起真实服务跑 initialize/tools/list/tools/call）

## 引用规则（对 Agent 的硬要求）

引用本库任何一条时，**必须同时保留出处与置信度**：
- `source.book` / `source.chapter` / `source.author`
- `confidence`（`原文可查` / `存在争议` / `估算` / …）
- `存在争议` 与 `估算` 的条目不能当定论陈述

批量条目原始文本来自中文维基百科，许可 **CC BY-SA 4.0**，转载须署名
「维基百科中文社区贡献者」并保留 `wiki_url`。

## 部署

推 `main` 分支即触发 GitHub Actions 自动部署到 GitHub Pages。
部署后必须跑 `python tools\deploy_guard.py <本地条目总数>` 确认线上 total 已更新
（Pages artifact 上传偶发失败，脚本会自动 rerun 最多 3 次）。

## 收录通道

- 官方 MCP Registry：`io.github.feng20100326/obscure-knowledge`
  （发布工作流 `.github/workflows/publish-mcp-registry.yml`，用 GitHub Actions OIDC 认证）
- punkpeye/awesome-mcp-servers PR #24064（要求仓库里有指向 Glama 收录页的 backlink）
- 收录进度记录：`tools/_discover_log.json`
