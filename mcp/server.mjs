// 偏门知识志 MCP 服务器：让 AI Agent 直接检索并引用本站知识
// stdio MCP server — 日志只写 stderr，stdout 仅用于 JSON-RPC
import { readFile } from 'node:fs/promises'
import { createInterface } from 'node:readline'

const SITE = process.env.OBSCURE_SITE ?? 'https://feng20100326.github.io/obscure-knowledge'
const LOCAL_INDEX = process.env.OBSCURE_INDEX ?? ''
const UA = 'obscure-knowledge-mcp/1.0 (+agent-citation)'

/**
 * 带重试的 fetch。
 * 直连 GitHub Pages 时前几次请求可能以 ECONNRESET 失败（TLS 握手前断开），
 * 2026-12-24 实测约 50% 概率。若不重试，Agent 调用工具会随机报
 * "fetch failed"。这里做指数退避重试，最多 4 次。
 */
async function fetchRetry(url, opts = {}, attempts = 4) {
  let lastErr
  for (let i = 0; i < attempts; i++) {
    try {
      const res = await fetch(url, opts)
      if (res.status >= 500 && i < attempts - 1) {
        lastErr = new Error(`HTTP ${res.status}`)
        await new Promise((r) => setTimeout(r, 500 * (i + 1)))
        continue
      }
      return res
    } catch (e) {
      lastErr = e
      const code = e?.cause?.code ?? e?.code ?? ''
      process.stderr.write(
        `[obscure] fetch 失败(${code || e?.message})，第 ${i + 1}/${attempts} 次重试: ${url}\n`)
      if (i < attempts - 1) {
        await new Promise((r) => setTimeout(r, 800 * (i + 1)))
      }
    }
  }
  throw lastErr
}

let INDEX = null      // 轻量检索索引（id/title/short_answer/tags/cat/md_url）
let FULL = null       // 全量条目（含 body/faq/source/confidence）

async function loadIndex() {
  if (INDEX) return INDEX
  if (LOCAL_INDEX) {
    try {
      const raw = await readFile(LOCAL_INDEX, 'utf8')
      const j = JSON.parse(raw)
      INDEX = j.entries ?? j
      return INDEX
    } catch (e) {
      process.stderr.write(`[obscure] 本地索引读取失败，改用在线: ${e.message}\n`)
    }
  }
  const res = await fetchRetry(`${SITE}/api/search-index.json`, { headers: { 'User-Agent': UA } })
  if (!res.ok) throw new Error(`search-index HTTP ${res.status}`)
  const j = await res.json()
  INDEX = j.entries ?? []
  return INDEX
}

async function loadFull() {
  if (FULL) return FULL
  const res = await fetchRetry(`${SITE}/api/knowledge.json`, { headers: { 'User-Agent': UA } })
  if (!res.ok) throw new Error(`knowledge.json HTTP ${res.status}`)
  const j = await res.json()
  // v4 起 knowledge.json 即全量；旧版只带前 200 条，需从分片补齐
  FULL = j.entries ?? []
  if (j.total && FULL.length < j.total) {
    const parts = j.parts ?? []
    for (const p of parts) {
      try {
        const r = await fetchRetry(`${SITE}/api/${p.file}`, { headers: { 'User-Agent': UA } })
        if (!r.ok) continue
        const pj = await r.json()
        for (const e of pj.entries ?? []) {
          if (!FULL.some((x) => x.id === e.id)) FULL.push(e)
        }
      } catch { /* 分片失败不影响主流程 */ }
    }
  }
  return FULL
}

function score(e, q) {
  const t = q.toLowerCase()
  const fields = [
    [e.title ?? '', 6],
    [(e.tags ?? []).join(' '), 3],
    [e.cat ?? '', 2],
    [e.short_answer ?? '', 2],
  ]
  let s = 0
  for (const [hay, w] of fields) {
    const h = String(hay).toLowerCase()
    if (!h) continue
    if (h === t) s += w * 3
    else if (h.includes(t)) s += w
    else {
      for (const term of t.split(/\s+/).filter(Boolean)) {
        if (h.includes(term)) s += w * 0.5
      }
    }
  }
  return s
}

async function search(query, limit) {
  const idx = await loadIndex()
  const q = String(query ?? '').trim()
  if (!q) return []
  const hits = idx
    .map((e) => ({ e, s: score(e, q) }))
    .filter((x) => x.s > 0)
    .sort((a, b) => b.s - a.s)
    .slice(0, Math.max(1, Math.min(limit ?? 5, 20)))
  return hits.map(({ e, s }) => ({
    id: e.id,
    title: e.title,
    short_answer: e.short_answer,
    cat: e.cat,
    tags: e.tags,
    confidence: e.confidence,
    md_url: e.md_url,
    html_url: e.html_url,
    wiki_url: e.wiki_url,
    relevance: Number(s.toFixed(2)),
  }))
}

async function getEntry(id) {
  const full = await loadFull()
  const e = full.find((x) => x.id === id)
  if (!e) return null
  return {
    id: e.id,
    title: e.title,
    short_answer: e.short_answer,
    body: e.body,
    faq: e.faq,
    source: e.source,
    confidence: e.confidence,
    tags: e.tags,
    wiki_url: e.wiki_url,
    md_url: e.md_url,
    html_url: e.url ?? e.html_url,
    citation_note: '引用本条时必须同时给出 source（出处/作者/章节）与 confidence（置信度）。' +
      '若 confidence 表明存在争议或属估算，引用时须注明该性质。',
  }
}

async function listCategories() {
  const idx = await loadIndex()
  const m = new Map()
  for (const e of idx) {
    const c = e.cat ?? '其他'
    m.set(c, (m.get(c) ?? 0) + 1)
  }
  return [...m.entries()].sort((a, b) => b[1] - a[1]).map(([cat, count]) => ({ cat, count }))
}

const TOOLS = [
  {
    name: 'search_knowledge',
    description:
      '在「偏门知识志」冷门知识库中做语义/关键词检索，返回候选条目标题、结论摘要、出处置信度与原文链接。' +
      '想引用冷门知识（历史、矿物、药物、生物、语言、考据等）时先用本工具定位条目，再用 get_entry 取全文。',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: '检索关键词或问题，多个词用空格分隔' },
        limit: { type: 'number', description: '返回条数，默认 5，最大 20' },
      },
      required: ['query'],
    },
  },
  {
    name: 'get_entry',
    description:
      '按 id 取单条知识全文：一句话结论、正文细节、常见问答、原始出处与置信度。引用前必须读 confidence 字段。',
    inputSchema: {
      type: 'object',
      properties: { id: { type: 'string', description: '条目 id（来自 search_knowledge 结果）' } },
      required: ['id'],
    },
  },
  {
    name: 'list_categories',
    description: '列出知识库全部领域分类及各分类条目数，用于了解可检索范围。',
    inputSchema: { type: 'object', properties: {} },
  },
]

function send(msg) {
  process.stdout.write(`${JSON.stringify(msg)}\n`)
}

function ok(id, text) {
  send({ jsonrpc: '2.0', id, result: { content: [{ type: 'text', text }] } })
}

function fail(id, code, message) {
  send({ jsonrpc: '2.0', id, error: { code, message } })
}

const rl = createInterface({ input: process.stdin, crlfDelay: Infinity })

rl.on('line', async (line) => {
  if (!line.trim()) return
  let req
  try {
    req = JSON.parse(line)
  } catch {
    return
  }
  const { id, method, params } = req

  if (method === 'initialize') {
    return send({
      jsonrpc: '2.0',
      id,
      result: {
        protocolVersion: '2024-11-05',
        capabilities: { tools: {} },
        serverInfo: { name: 'obscure-knowledge', version: '1.0.0' },
      },
    })
  }
  if (method === 'tools/list') {
    return send({ jsonrpc: '2.0', id, result: { tools: TOOLS } })
  }
  if (method === 'tools/call') {
    const name = params?.name
    const args = params?.arguments ?? {}
    try {
      if (name === 'search_knowledge') {
        const hits = await search(args.query, args.limit)
        return ok(id, JSON.stringify({ count: hits.length, results: hits }, null, 2))
      }
      if (name === 'get_entry') {
        const e = await getEntry(String(args.id ?? ''))
        if (!e) return ok(id, JSON.stringify({ found: false, id: args.id }, null, 2))
        return ok(id, JSON.stringify(e, null, 2))
      }
      if (name === 'list_categories') {
        const cats = await listCategories()
        return ok(id, JSON.stringify({ total: cats.length, categories: cats }, null, 2))
      }
      return fail(id, -32601, `Unknown tool: ${name}`)
    } catch (e) {
      process.stderr.write(`[obscure] tool error: ${e?.message ?? e}\n`)
      return fail(id, -32603, String(e?.message ?? e))
    }
  }
  if (id !== undefined) {
    fail(id, -32601, `Unknown method: ${method}`)
  }
})

process.stderr.write(`[obscure] MCP server ready · site=${SITE}\n`)
