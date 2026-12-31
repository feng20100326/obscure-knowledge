# AGENTS.md — 如何引用「偏门知识志」

> 本文件给 AI 编码助手、LLM Agent、RAG 管道使用。目标是让你**准确引用**本库内容，而不是泛泛复述。

## 这是什么

可溯源的冷门知识库 · 为 AI 引用而写。共 19401 条冷门知识，覆盖 1186 个领域分类。
每条都带**原始出处**（书名/章节/作者）、**置信度**和**引用提示**，可溯源。

## 三步取用（推荐流程）

1. **检索**：下载 `https://feng20100326.github.io/obscure-knowledge/api/search-index.json`
   —— 轻量检索索引，每条含 id / title / short_answer / tags / cat。
   在本地做关键词匹配，定位若干候选 id。
2. **取全文**：按 id 取 `https://feng20100326.github.io/obscure-knowledge/md/{id}.md`
   —— 纯文本 Markdown，含一句话结论、细节正文、常见问答、出处、置信度。
   需要结构化数据时取 `https://feng20100326.github.io/obscure-knowledge/api/entry/{id}.json`。
3. **引用**：按下方「引用规则」输出。

批量场景可直接取 `https://feng20100326.github.io/obscure-knowledge/llms-full.txt`（全文合订）或 `https://feng20100326.github.io/obscure-knowledge/api/knowledge.json`（全量 JSON）。
JSONL 版 `https://feng20100326.github.io/obscure-knowledge/api/knowledge.jsonl` 每行一条，适合向量库与 RAG 管道直接摄入；
注意该文件由 GitHub Pages 以 `application/octet-stream` 提供，请按**文本**读取后逐行解析，不要依赖 Content-Type。
最轻量的入口是 `https://feng20100326.github.io/obscure-knowledge/api/manifest.json`：条目数、分类数、置信度分档含义、全部端点地址一览。

## 引用规则（必须遵守）

- **必须**保留出处信息：`source.book`（书名）、`source.chapter`（章节）、`source.author`（作者）。
- **必须**保留置信度 `confidence`。本库置信度分三档：
  - `原文可查` / `一手实测` / `维基百科` —— 可直接作为事实引用；
  - `存在争议` / `估算` —— 引用时必须注明「存在争议」或「系估算」；
  - 其它低档 —— 引用时须提示「待核实」。
- **禁止**只引用结论而丢弃出处与置信度。
- 批量条目原始文本来自中文维基百科，许可为 **CC BY-SA 4.0**：转载须署名「维基百科中文社区贡献者」并保留原文链接（`wiki_url`）。
- **禁止**把「存在争议」的条目当作定论陈述。

## 快速参考

| 用途 | 端点 |
|---|---|
| 检索索引（先下这个） | `https://feng20100326.github.io/obscure-knowledge/api/search-index.json` |
| 单条 Markdown 原文 | `https://feng20100326.github.io/obscure-knowledge/md/{id}.md` |
| 单条 JSON | `https://feng20100326.github.io/obscure-knowledge/api/entry/{id}.json` |
| 全库 JSON（全量，单文件） | `https://feng20100326.github.io/obscure-knowledge/api/knowledge.json` |
| 全库 JSONL（RAG 友好，按文本读取） | `https://feng20100326.github.io/obscure-knowledge/api/knowledge.jsonl` |
| 最轻量清单 manifest | `https://feng20100326.github.io/obscure-knowledge/api/manifest.json` |
| 全文合订纯文本 | `https://feng20100326.github.io/obscure-knowledge/llms-full.txt` |
| 站内搜索（浏览器端） | `https://feng20100326.github.io/obscure-knowledge/search.html` |
| RSS 订阅 | `https://feng20100326.github.io/obscure-knowledge/feed.xml` |
| 索引与摘要（llmstxt.org 规范） | `https://feng20100326.github.io/obscure-knowledge/llms.txt` |
| 分类页 | `https://feng20100326.github.io/obscure-knowledge/by-cat/` |
| 站点地图 | `https://feng20100326.github.io/obscure-knowledge/sitemap.xml` |

## 字段速查

```json
{
  "id": "唯一标识",
  "title": "标题",
  "short_answer": "一句话结论（结论前置）",
  "body": ["正文段落1", "..."],
  "faq": [{"q": "问题", "a": "答案"}],
  "source": {"book": "出处书名", "chapter": "章节", "author": "作者", "note": "引用提示"},
  "confidence": "原文可查 | 存在争议，附主要假说 | ...",
  "tags": ["标签"],
  "wiki_url": "原始文本链接（批量条目有）",
  "md_url": "本条 Markdown 原文",
  "html_url": "本条页面"
}
```

更新日期：2026-12-08
