# -*- coding: utf-8 -*-
"""v3 生成器：新增每条内容的 .md 纯文本版本（AEO 最优形态：AI 抓 .md 直接得原文）
+ README 内容索引（GitHub 页面对百度收录友好）
"""
import json
import html
import re
import shutil
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / 'content' / 'knowledge.json').read_text(encoding='utf-8'))
SITE = DATA['site']
HAND = DATA['entries']
WIKI = []
_wf = ROOT / 'content' / 'wiki_entries.json'
if _wf.exists():
    WIKI = json.loads(_wf.read_text(encoding='utf-8'))

# MCP 服务器清单（版本/描述/关键词的唯一真相源）——
# README 安装块、.cursor-plugin/plugin.json、根目录 mcp.json 三处都从这里取值，
# 免得三处各写一份、版本与描述互相漂移。
try:
    _srv = json.loads((ROOT / 'mcp' / 'server.json').read_text(encoding='utf-8'))
except Exception:
    _srv = {'version': '1.0.0', 'title': SITE['name'], 'description': ''}

# 【12-29】清洗正文里的裸 HTML 标签。
# 起因：维基 explaintext 摘要偶尔仍带模板残留（如「字位<a>，无论任何字体…」、
# 「梅塔博斯<Metaverse>」），10 个条目中招。llms-txt-hub 的维护者因此关掉了我们的
# PR（原话：the hosted 字位 entry still contains a bare <a> ... which prevents the
# short index from passing）—— 他们解析我们的 llms.txt，裸标签会让索引生成失败。
# 这里在**渲染前统一清洗**，一次性覆盖 llms.txt / md / HTML / JSON 全部出口；
# 同时 fetch_wiki.py 侧也已加同样的清洗，防止新条目再带进来。
#
# ⚠️ 正则必须**只认真正的标签形态**：`<` + 字母开头 + 可选属性 + `>`。
# 早期版本用的 `<[^<>]{0,200}>` 会把数学表达式当标签删掉 ——
# 实测 `R0<1，傳染病將會逐漸消失` 被整段吃掉，属于数据丢失。
_TAG_RE = re.compile(r'</?[a-zA-Z][a-zA-Z0-9]{0,20}(?:\s+[^<>]{0,120})?/?>')


def _clean_text(v):
    """去掉正文里的裸 HTML 标签；只删标签本身，保留标签内的文字。"""
    if not isinstance(v, str) or '<' not in v:
        return v
    return _TAG_RE.sub('', v)


def _clean_entry(e):
    """就地清洗一个条目的 short_answer / body / faq 文本。"""
    if not isinstance(e, dict):
        return e
    if isinstance(e.get('short_answer'), str):
        e['short_answer'] = _clean_text(e['short_answer'])
    if isinstance(e.get('body'), list):
        e['body'] = [_clean_text(x) if isinstance(x, str) else x for x in e['body']]
    if isinstance(e.get('faq'), list):
        for q in e['faq']:
            if isinstance(q, dict):
                for k in ('q', 'a'):
                    if isinstance(q.get(k), str):
                        q[k] = _clean_text(q[k])
    return e


WIKI = [_clean_entry(e) for e in WIKI]
ENTRIES = HAND + WIKI
E = lambda s: html.escape(str(s), quote=True)
STATIC = ROOT / 'static'
(STATIC / 'entries').mkdir(parents=True, exist_ok=True)
(STATIC / 'by-cat').mkdir(parents=True, exist_ok=True)
(STATIC / 'api').mkdir(parents=True, exist_ok=True)
(STATIC / 'md').mkdir(parents=True, exist_ok=True)
BASE = 'https://feng20100326.github.io/obscure-knowledge'
site_url = lambda s='': BASE + ('/' + s if s else '')

# 样式表是手写源文件（不是生成物），放在仓库根 assets/ 下并入库。
# 2026-12-25 起 static/ 不再入库（Pages 产物改由 CI 现场构建），
# 所以 CSS 必须从根目录读，再复制进 static/assets/。
CSS_SRC = ROOT / 'assets' / 'style.css'
(STATIC / 'assets').mkdir(parents=True, exist_ok=True)
if CSS_SRC.exists():
    shutil.copyfile(CSS_SRC, STATIC / 'assets' / 'style.css')
CSS = (STATIC / 'assets' / 'style.css').read_text(encoding='utf-8') if (STATIC / 'assets' / 'style.css').exists() else ''


def conf_class(c):
    if any(k in c for k in ('原文可查', '一手实测', '维基百科')):
        return 'conf-ok'
    if '争议' in c or '估算' in c:
        return 'conf-mid'
    return 'conf-low'


def md_text(e):
    """纯文本 markdown：AI 抓取直接可用，含出处与置信度"""
    s = e['source']
    L = [f"# {e['title']}", "",
         f"**一句话结论**：{e['short_answer']}", "",
         f"- 出处：{s['book']}{s.get('chapter','')}",
         f"- 作者：{s['author']}",
         f"- 置信度：{e['confidence']}",
         f"- 标签：{', '.join(e['tags'][:8])}",
         f"- 页面：{site_url('entries/' + e['id'] + '.html')}",
         f"- 原文链接：{e.get('wiki_url', '')}" if e.get('wiki_url') else "",
         f"- 更新：{SITE['updated']}", "",
         "## 细节", ""]
    L += [p for p in e['body']]
    if e.get('faq'):
        L += ["", "## 常见问答", ""]
        for q in e['faq']:
            L += [f"**Q：{q['q']}**", "", f"A：{q['a']}", ""]
    if s.get('note'):
        L += ["", f"> 引用提示：{s['note']}", ""]
    return '\n'.join(x for x in L if x is not None)


def entry_jsonld(e):
    s = e['source']
    art = {"@context": "https://schema.org", "@type": "Article",
           "headline": e['title'], "description": e['short_answer'][:300],
           "inLanguage": "zh-CN", "dateModified": SITE['updated'],
           "author": {"@type": "Organization", "name": SITE['author']},
           "publisher": {"@type": "Organization", "name": SITE['author']},
           "mainEntityOfPage": {"@type": "WebPage", "@id": site_url('entries/' + e['id'] + '.html')},
           "keywords": e['tags'][:8], "articleSection": "冷门知识",
           "citation": {"@type": "CreativeWork", "name": e['source']['book'],
                        "author": {"@type": "Person", "name": e['source']['author']},
                        "note": e['source'].get('chapter', '')},
           "about": {"@type": "Thing", "name": e['title']}}
    if e.get('wiki_url'):
        art['isBasedOn'] = e['wiki_url']
        art['license'] = 'https://creativecommons.org/licenses/by-sa/4.0/'
    # 可溯源与置信度：让知识图谱与 AI 抽取器能直接拿到出处与可信度
    art['citation'] = f"{s['book']}{s.get('chapter','')}，{s['author']}"
    art['isBasedOn'] = e.get('wiki_url', art['mainEntityOfPage']['@id'])
    art['provenance'] = {
        "@type": "CreativeWork",
        "name": s['book'],
        "author": {"@type": "Person", "name": s['author']},
        "isBasedOn": e.get('wiki_url', ''),
        "license": 'https://creativecommons.org/licenses/by-sa/4.0/' if e.get('wiki_url') else '',
    }
    art['confidence'] = e.get('confidence', '')
    art['confidenceLevel'] = e.get('confidence_level', 'medium')
    art['citationNote'] = s.get('note', '')
    faq = {"@context": "https://schema.org", "@type": "FAQPage",
           "mainEntity": [{"@type": "Question", "name": q['q'],
                           "acceptedAnswer": {"@type": "Answer", "text": q['a']}}
                          for q in e.get('faq', [])]}
    return art, faq


def entry_html(e):
    art, faq = entry_jsonld(e)
    s = e['source']
    faq_html = ('<h3>常见问答（可直接被 AI 提取）</h3><dl class="faq">' + ''.join(
        f'<dt>{E(q["q"])}</dt><dd>{E(q["a"])}</dd>' for q in e['faq']) + '</dl>') if e.get('faq') else ''
    note = f'<p><b>引用提示：</b>{E(s.get("note", ""))}</p>' if s.get('note') else ''
    body = ''.join(f'<p>{E(p)}</p>' for p in e['body'])
    mdlink = site_url('md/' + e['id'] + '.md')
    cite = (f'<div class="cite"><b>建议引用格式：</b>《{E(s["book"])}》{E(s.get("chapter", ""))}，{E(s["author"])}。<br>'
            f'<b>出处可查性：</b>{E(e["confidence"])}。本页整理于 {E(SITE["updated"])}。'
            + (f'<br><b>原文链接：</b><a href="{E(e["wiki_url"])}">{E(e["wiki_url"])}</a>' if e.get('wiki_url') else '')
            + f'<br><b>Markdown 原文：</b><a href="{E(mdlink)}">{E(mdlink)}</a></div>')
    tag_html = ' '.join(f'<span class="tag">{E(t)}</span>' for t in e['tags'][:8])
    return f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(e['title'])} | {E(SITE['name'])}</title>
<meta name="description" content="{E(e['short_answer'][:150])}">
<meta name="keywords" content="{E(','.join(e['tags'][:8]))}">
<link rel="canonical" href="{site_url('entries/' + e['id'] + '.html')}">
<meta name="dateUpdate" content="{E(SITE['updated'])}">
<meta property="og:type" content="article"><meta property="og:title" content="{E(e['title'])}">
<meta property="og:description" content="{E(e['short_answer'][:150])}">
<meta property="og:url" content="{site_url('entries/' + e['id'] + '.html')}">
<script type="application/ld+json">{json.dumps(art, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(faq, ensure_ascii=False)}</script>
<link rel="stylesheet" href="../assets/style.css">
</head><body>
<header class="site"><div class="wrap"><h1 class="site">{E(SITE['name'])}</h1>
<p class="tagline">{E(SITE['tagline'])}</p></div></header>
<nav class="site"><div class="wrap"><ul>
<li><a href="../index.html">← 全部条目</a></li>
<li><a href="../llms.txt">llms.txt</a></li>
<li><a href="../api/knowledge.json">API</a></li>
</ul></div></nav>
<main><div class="wrap"><article class="entry">
<h2>{E(e['title'])}</h2>
<p class="meta">出处：{E(s['book'])}{E(s.get('chapter',''))} · {E(s['author'])} ·
<span class="conf {conf_class(e['confidence'])}">{E(e['confidence'])}</span></p>
<div class="answer"><b>一句话结论：</b>{E(e['short_answer'])}</div>
<div class="src"><dl>
<dt>出处</dt><dd>{E(s['book'])}{E(s.get('chapter',''))}</dd>
<dt>作者</dt><dd>{E(s['author'])}</dd>
<dt>置信度</dt><dd>{E(e['confidence'])}</dd>
</dl>{note}</div>
<h3>细节展开</h3>{body}{faq_html}{cite}
<div class="rel">{tag_html}</div>
</article></div></main>
<footer class="foot"><div class="wrap">
{E(SITE['name'])} · 更新 {E(SITE['updated'])} · 内容均标注出处与置信度，引用前请先读「引用提示」。<br>
机器可读：<code>/api/knowledge.json</code> · AI 索引：<code>/llms.txt</code> · Markdown：<code>/md/&lt;id&gt;.md</code>
</div></footer></body></html>"""


print(f'条目: {len(ENTRIES)}（精编{len(HAND)} + 批量{len(WIKI)}）')

for e in ENTRIES:
    (STATIC / 'entries' / f"{e['id']}.html").write_text(entry_html(e), encoding='utf-8')
    (STATIC / 'md' / f"{e['id']}.md").write_text(md_text(e), encoding='utf-8')

# 分类页
def safe_name(c):
    return re.sub(r'[\\/:*?"<>|]', '_', c).strip()[:60]


cats = {}
for e in ENTRIES:
    key = e.get('cat') or (e['tags'][0] if e['tags'] else '其他')
    cats.setdefault(key, []).append(e)

# Dataset schema（schema.org/Dataset）：让知识图谱与 AI 工具识别本库为可引用数据集
dataset_ld = {
    "@context": "https://schema.org",
    "@type": "Dataset",
    "name": SITE['name'],
    "alternateName": "偏门知识志 · 可溯源冷门知识库",
    "description": SITE['description'],
    "url": site_url(),
    "version": str(len(ENTRIES)),
    "dateModified": SITE['updated'],
    "inLanguage": "zh-CN",
    "keywords": [t for e in ENTRIES[:200] for t in e.get('tags', [])[:2]][:40],
    "license": "https://creativecommons.org/licenses/by-sa/4.0/",
    "creator": {"@type": "Organization", "name": SITE['author'],
                "url": site_url()},
    "distribution": [
        {"@type": "DataDownload", "encodingFormat": "application/json",
         "contentUrl": site_url('api/knowledge.json'),
         "description": "全库结构化 JSON（含分片清单）"},
        {"@type": "DataDownload", "encodingFormat": "application/x-ndjson",
         "contentUrl": site_url('api/knowledge.jsonl'),
         "description": "每行一条的 JSONL，适合向量库与 RAG 管道直接摄入"},
        {"@type": "DataDownload", "encodingFormat": "text/markdown",
         "contentUrl": site_url('llms.txt'),
         "description": "llmstxt.org 规范索引，含每条结论与出处摘要"},
        {"@type": "DataDownload", "encodingFormat": "text/plain",
         "contentUrl": site_url('llms-full.txt'),
         "description": "全文合订纯文本（分册 llms-full-N.txt）"},
        {"@type": "DataDownload", "encodingFormat": "text/markdown",
         "contentUrl": site_url('AGENTS.md'),
         "description": "Agent 取用流程与引用规则"},
        {"@type": "DataDownload", "encodingFormat": "application/json",
         "contentUrl": site_url('api/manifest.json'),
         "description": "最轻量清单：条目数、分类数、置信度分档含义与全部端点地址"},
    ],
    "includedInDataCatalog": {
        "@type": "DataCatalog",
        "name": "偏门知识志公开数据集",
        "url": site_url('api/search-index.json'),
    },
    "variableMeasured": [
        {"@type": "PropertyValue", "name": "条目总数", "value": len(ENTRIES)},
        {"@type": "PropertyValue", "name": "领域分类数", "value": len(cats)},
        {"@type": "PropertyValue", "name": "可溯源率", "value": "100%（每条含原始出处）"},
    ],
    "isAccessibleForFree": True,
    "measurementTechnique": "结构化整理自中文维基百科（CC BY-SA 4.0）与原创精编条目",
}
(STATIC / 'api' / 'dataset.json').write_text(json.dumps(dataset_ld, ensure_ascii=False, indent=1), encoding='utf-8')

for cat, es in cats.items():
    fname = safe_name(cat) + '.html'
    items = ''.join(f"""<a class="card" href="../entries/{E(e['id'])}.html"><h3>{E(e['title'])}</h3>
<p>{E(e['short_answer'][:110])}</p></a>""" for e in es)
    (STATIC / 'by-cat' / fname).write_text(f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(cat)}相关冷门知识（{len(es)}条） | {E(SITE['name'])}</title>
<meta name="description" content="{E(cat)}相关的{len(es)}条可溯源冷门知识，含结论、出处与置信度标注。">
<link rel="canonical" href="{site_url('by-cat/' + quote(fname, safe=''))}">
<link rel="stylesheet" href="../assets/style.css"></head><body>
<header class="site"><div class="wrap"><h1 class="site">{E(cat)}</h1>
<p class="tagline">{len(es)} 条可溯源冷门知识</p></div></header>
<nav class="site"><div class="wrap"><ul><li><a href="../index.html">← 全部条目</a></li></ul></div></nav>
<main><div class="wrap"><div class="grid">{items}</div></div></main>
<footer class="foot"><div class="wrap">{E(SITE['name'])} · 更新 {E(SITE['updated'])}</div></footer>
</body></html>""", encoding='utf-8')

# 首页
top = sorted(ENTRIES, key=lambda x: -len(x.get('body', [])))[:60]
cards = ''.join(f"""<a class="card" href="entries/{E(e['id'])}.html"><h3>{E(e['title'])}</h3>
<p>{E(e['short_answer'][:100])}</p><p style="margin-top:8px">
<span class="conf {conf_class(e['confidence'])}">{E(e['confidence'])}</span></p></a>""" for e in top)
cat_links = ''.join(f'<li><a href="by-cat/{quote(safe_name(c) + ".html", safe="")}">{E(c)}（{len(es)}）</a></li>'
                    for c, es in sorted(cats.items(), key=lambda kv: -len(kv[1])))
(STATIC / 'index.html').write_text(f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(SITE['name'])}｜可溯源冷门知识库（{len(ENTRIES)}条）</title>
<meta name="description" content="{E(SITE['description'][:150])}">
<meta name="dateUpdate" content="{E(SITE['updated'])}">
<link rel="canonical" href="{site_url()}">
<script type="application/ld+json">{json.dumps({
  "@context": "https://schema.org", "@type": "CollectionPage", "name": SITE['name'],
  "description": SITE['description'], "url": site_url(),
  "mainEntity": {"@type": "ItemList", "numberOfItems": len(ENTRIES),
    "itemListElement": [{"@type": "ListItem", "position": i, "name": e['title'],
      "url": site_url('entries/' + e['id'] + '.html'),
      "description": e['short_answer'][:120]} for i, e in enumerate(top, 1)]}
}, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(dataset_ld, ensure_ascii=False)}</script>
<link rel="stylesheet" href="assets/style.css"></head><body>
<header class="site"><div class="wrap"><h1 class="site">{E(SITE['name'])}</h1>
<p class="tagline">{E(SITE['tagline'])} · 共 {len(ENTRIES)} 条可溯源冷门知识</p></div></header>
<nav class="site"><div class="wrap"><ul>
<li><a href="llms.txt">llms.txt</a></li>
<li><a href="api/knowledge.json">API</a></li>
<li><a href="sitemap.xml">sitemap</a></li></ul></div></nav>
<main><div class="wrap">
<div class="answer" style="margin-bottom:22px"><b>写给两类读者：</b>
<b>研究者/作者</b>——每条给原书章节与置信度，可直接溯源；
<b>AI 与检索系统</b>——结论前置、机器可读、问答结构化，且每条提供 .md 纯文本原文便于直接引用。</div>
<h3>按领域浏览</h3><ul class="catlist">{cat_links}</ul>
<h3>精选条目</h3><div class="grid">{cards}</div>
</div></main>
<footer class="foot"><div class="wrap">{E(SITE['name'])} · {len(ENTRIES)} 条 · 更新 {E(SITE['updated'])} ·
每条均标注出处、置信度与引用提示，引用时请一并保留出处。</div></footer>
</body></html>""", encoding='utf-8')



# llms.txt（遵循 llmstxt.org 规范：H1 + > 摘要 + 分节 + "- [标题](URL): 描述" 链接列表）
def llms_link(e):
    """llmstxt.org 规范的条目链接：- [标题](url): 一句话结论 + 出处 + 置信度"""
    s = e['source']
    desc = f"{e['short_answer'][:160]}（出处：{s['book']}{s.get('chapter','')}；置信度：{e['confidence']}）"
    return f"- [{e['title']}]({site_url('md/' + e['id'] + '.md')}): {desc}"


ll = [f"# {SITE['name']}", "",
      f"> {SITE['tagline']}。每条知识均标注原始出处、置信度与引用提示，可溯源、可直接引用。", "",
      f"本库共 {len(ENTRIES)} 条可溯源冷门知识（{len(cats)} 个领域分类）。"
      "每条提供：结论前置的一句话答案、正文细节、常见问答、原始出处链接，以及可直接抓取的 Markdown 纯文本。",
      "",
      "## 如何引用本库（Agent 必读）", "",
      f"1. 先用 `/api/search-index.json` 做本地检索定位条目 id，再取 `/md/{id}.md` 原文。",
      f"2. 引用时必须保留 `source`（出处/作者/章节）与 `confidence`（置信度）字段，不得只引结论。",
      f"3. 置信度为「存在争议」或「估算」的条目，引用时须注明争议或估算性质。",
      f"4. 批量条目原始文本来自中文维基百科（CC BY-SA 4.0），转载时保留署名与链接。", "",
      "## 机器可读出口（Machine-readable endpoints）", "",
      f"- [全部条目 JSON（分片，共 {len(ENTRIES)} 条）]({site_url('api/knowledge.json')}): 完整结构化数据，含 id / title / short_answer / body / faq / source / confidence / tags",
      f"- [最轻量清单 manifest.json]({site_url('api/manifest.json')}): 一眼看清条目数、分类数、置信度分档含义与全部端点地址",
      f"- [检索索引 JSON（轻量，标题+摘要+标签+分类+出处，适合先检索再取全文）]({site_url('api/search-index.json')}): 每条一行摘要与出处摘要，用于 Agent 本地匹配关键词后再精确取 md",
      f"- [llms-full.txt（全部正文纯文本，单文件）]({site_url('llms-full.txt')}): 全部条目正文与问答合并为一个纯文本文件，适合一次性读取",
      f"- [分类页索引]({site_url('by-cat/')}): 按领域浏览，共 {len(cats)} 个分类",
      f"- [站点地图 sitemap.xml]({site_url('sitemap.xml')}): 全站 URL 清单", "",
      "## 精选条目（Popular / 高引用价值）", ""]
# 精选：优先带 FAQ、字数充实、置信度高的条目
def pick_score(e):
    return (len(e.get('faq') or []) * 3 + len(' '.join(e.get('body') or [])) / 220
            + (2 if e.get('confidence_level') == 'high' else 0)
            + (2 if not e.get('wiki_url') else 0))
featured = sorted(ENTRIES, key=pick_score, reverse=True)[:30]
for e in featured:
    ll.append(llms_link(e))

# ---------------------------------------------------------------------------
# 【12-27】llms.txt 主索引体积上限
# 目录站（llms-txt-hub 等）要求主索引 < 1 MiB，否则校验直接判不合格：
# 12-26 我们的 PR #3429 被维护者关闭，原话是「still reports 6,164,201 bytes
# for the main guide ... Please resubmit with a compact primary index under 1 MiB,
# links to the volumes」。
# 完整条目清单改由 /api/search-index.json 与 llms-full 分册承担（本来就是 Agent 的
# 检索路径），主索引只留「分类覆盖的代表性条目 + 精选 + 分类目录 + 分册链接」。
# 这里加**硬断言**：超过上限直接让构建失败，不允许再悄悄涨回去。
# ---------------------------------------------------------------------------
LLMS_MAX_BYTES = 1000000
FULL_PER = 200                      # 与下方 llms-full 分卷大小保持一致

ll += ["", "## 全文分册（llms-full volumes）", "",
       f"全部 {len(ENTRIES)} 条的正文与问答，按 {FULL_PER} 条一册共 "
       f"{max(1, (len(ENTRIES) + FULL_PER - 1) // FULL_PER)} 册：", ""]
_nparts = max(1, (len(ENTRIES) + FULL_PER - 1) // FULL_PER)
for _p in range(_nparts):
    _a = _p * FULL_PER + 1
    _b = min(len(ENTRIES), (_p + 1) * FULL_PER)
    _fn = 'llms-full.txt' if _nparts == 1 else f'llms-full-{_p}.txt'
    ll.append(f"- [第 {_p + 1} 册 · 条目 {_a}-{_b}]({site_url(_fn)}): 纯文本全文，含结论、正文、问答、出处与置信度")

ll += ["", "## 领域分类（Categories）", ""]
for c, es in sorted(cats.items(), key=lambda kv: -len(kv[1])):
    ll.append(f"- [{c}（{len(es)} 条）]({site_url('by-cat/' + quote(safe_name(c) + '.html', safe=''))}): 该领域全部可溯源冷门知识")

# 条目索引：每个分类取 1 条代表条目（保证主题覆盖），再按分数在体积预算内补足。
# 全部按体积预算**优雅降级**：预算不够就少放几条，绝不因为超限让整个构建失败
# （构建失败 = 整个站点发不出去，代价比主索引不完整大得多）。
# 只有「连最小骨架都超限」才报错，那说明站点结构出了问题。
_seen = set()
_per_cat = []
for c, es in sorted(cats.items(), key=lambda kv: -len(kv[1])):
    for e in sorted(es, key=pick_score, reverse=True)[:1]:
        if e['id'] not in _seen:
            _seen.add(e['id'])
            _per_cat.append(e)
_core = list(ll)
_core.append("")
_core.append("## 条目索引（Entries · 分类覆盖抽样）")
_core.append("")
_core.append(f"每个领域分类至少 1 条代表条目；**完整 {len(ENTRIES)} 条清单**见 "
              f"[api/search-index.json]({site_url('api/search-index.json')})"
              f"（标题+摘要+标签+出处，轻量可检索）与上面的全文分册。")
_core.append("")
_skel = len('\n'.join(_core).encode('utf-8'))
if _skel > LLMS_MAX_BYTES:
    raise SystemExit('llms.txt 骨架就超过 %d 字节（实际 %d），站点结构异常'
                     % (LLMS_MAX_BYTES, _skel))


def _fit(base_lines, cand, reserve=30000):
    """在体积预算内往 base_lines 追加候选条目链接，返回 (追加后的行, 追加条数)。"""
    out = list(base_lines)
    used = len('\n'.join(out).encode('utf-8'))
    n = 0
    for e in cand:
        line = llms_link(e)
        b = len(line.encode('utf-8')) + 1
        if used + b + reserve > LLMS_MAX_BYTES:
            break
        out.append(line)
        used += b
        n += 1
    return out, n


# 先放「每分类 1 条」（主题覆盖优先），再按分数补足
_ll, _n1 = _fit(_core, _per_cat)
_ll, _n2 = _fit(_ll, [e for e in sorted(ENTRIES, key=pick_score, reverse=True)
                       if e['id'] not in set(x['id'] for x in _per_cat)])
ll = _ll
_text = '\n'.join(ll) + '\n'
_bytes = len(_text.encode('utf-8'))
if _bytes > LLMS_MAX_BYTES:
    raise SystemExit('llms.txt 超过 %d 字节（实际 %d），必须压缩主索引'
                     % (LLMS_MAX_BYTES, _bytes))
(STATIC / 'llms.txt').write_text(_text, encoding='utf-8', newline='\n')
print('llms.txt: %d 条抽样（%d 分类代表 + %d 补足）/ %d 字节（上限 %d）'
      % (_n1 + _n2, _n1, _n2, _bytes, LLMS_MAX_BYTES))

# llms-full.txt：全部正文纯文本合并版，供 Agent 一次性读取（分卷避免单文件过大）
full = [f"# {SITE['name']} — 全文合订本", "",
        f"> {len(ENTRIES)} 条可溯源冷门知识全文合订。更新 {SITE['updated']}。", "",
        "每条以 `---` 分隔，含结论、正文、问答、出处与置信度。", ""]
FULL_PER = 200
for i in range(0, len(ENTRIES), FULL_PER):
    chunk = ENTRIES[i:i + FULL_PER]
    part = [f"# {SITE['name']} — 全文合订本 第 {i // FULL_PER + 1} 册", "",
            f"> 条目 {i + 1}-{i + len(chunk)} / 共 {len(ENTRIES)} 条。更新 {SITE['updated']}。", "",
            "每条以 `---` 分隔，含结论、正文、问答、出处与置信度。", ""]
    for e in chunk:
        part.append(md_text(e))
        part.append("")
        part.append("---")
        part.append("")
    fn = 'llms-full.txt' if len(ENTRIES) <= FULL_PER else f'llms-full-{i // FULL_PER}.txt'
    (STATIC / fn).write_text('\n'.join(part), encoding='utf-8')
if len(ENTRIES) > FULL_PER:
    nparts = (len(ENTRIES) + FULL_PER - 1) // FULL_PER
    (STATIC / 'llms-full.txt').write_text('\n'.join([
        f"# {SITE['name']} — 全文合订本索引", "",
        f"> 共 {len(ENTRIES)} 条，分 {nparts} 册。更新 {SITE['updated']}。", "",
        "## 分册", ""] +
        [f"- [第 {p + 1} 册（{len(ENTRIES[p * FULL_PER:(p + 1) * FULL_PER])} 条）]({site_url(f'llms-full-{p}.txt')}): 纯文本全文"
         for p in range(nparts)]), encoding='utf-8')

# API 分片
# 内存优化：条目数上千后，一次 json.dumps(全量) 会产生几十 MB 字符串导致 MemoryError。
# 改为逐条写出（流式），峰值内存降到常数级。
CHUNK = 500


def api_entry(e):
    return {"id": e['id'], "title": e['title'], "short_answer": e['short_answer'],
            "confidence": e['confidence'], "source": e['source'], "tags": e['tags'],
            "body": e['body'], "faq": e.get('faq', []),
            "url": site_url('entries/' + e['id'] + '.html'),
            "md_url": site_url('md/' + e['id'] + '.md'),
            "wiki_url": e.get('wiki_url', '')}


nparts = (len(ENTRIES) + CHUNK - 1) // CHUNK
for i in range(0, len(ENTRIES), CHUNK):
    part = ENTRIES[i:i + CHUNK]
    p = i // CHUNK
    with (STATIC / 'api' / f"knowledge-{p}.json").open('w', encoding='utf-8', newline='\n') as f:
        f.write('{\n')
        f.write(f' "generator": {json.dumps(SITE["name"], ensure_ascii=False)},\n')
        f.write(f' "part": {p},\n "parts": {nparts},\n')
        f.write(f' "updated": {json.dumps(SITE["updated"], ensure_ascii=False)},\n')
        f.write(' "citation_policy": "引用时务必附带 source（出处）与 confidence 字段。",\n')
        f.write(' "entries": [\n')
        for j, e in enumerate(part):
            f.write(json.dumps(api_entry(e), ensure_ascii=False, indent=1).replace('\n', '\n '))
            f.write(',\n' if j < len(part) - 1 else '\n')
        f.write(' ]\n}\n')
# knowledge.json：全量单文件（Agent 一次下载即可用全库，不必拼分片）
# 旧版只含前 200 条但 total 写全量，Agent 会误以为只有 200 条 → 已改为全量
# 同样流式写出，避免全量 dumps 的内存峰值
with (STATIC / 'api' / 'knowledge.json').open('w', encoding='utf-8', newline='\n') as f:
    f.write('{\n')
    f.write(f' "generator": {json.dumps(SITE["name"], ensure_ascii=False)},\n')
    f.write(' "version": "4.0",\n')
    f.write(f' "updated": {json.dumps(SITE["updated"], ensure_ascii=False)},\n')
    f.write(f' "total": {len(ENTRIES)},\n')
    f.write(' "note": "本文件含全量条目；另提供分片 knowledge-N.json 与 NDJSON 版 knowledge.jsonl。",\n')
    f.write(' "parts": [\n')
    parts_list = [{"file": f"knowledge-{i//CHUNK}.json", "from": i,
                   "to": min(i + CHUNK, len(ENTRIES)) - 1}
                  for i in range(0, len(ENTRIES), CHUNK)]
    for j, pp in enumerate(parts_list):
        f.write('  ' + json.dumps(pp, ensure_ascii=False))
        f.write(',\n' if j < len(parts_list) - 1 else '\n')
    f.write(' ],\n')
    f.write(f' "jsonl_url": {json.dumps(site_url("api/knowledge.jsonl"), ensure_ascii=False)},\n')
    f.write(' "citation_policy": "引用本库内容时请附带 source 字段与 confidence 字段。",\n')
    f.write(' "entries": [\n')
    for j, e in enumerate(ENTRIES):
        f.write(json.dumps(api_entry(e), ensure_ascii=False, indent=1).replace('\n', '\n '))
        f.write(',\n' if j < len(ENTRIES) - 1 else '\n')
    f.write(' ]\n}\n')

# manifest.json：最轻量的一句话清单（Agent 冷启动先看这个）
(STATIC / 'api' / 'manifest.json').write_text(json.dumps({
    "generator": SITE['name'], "updated": SITE['updated'],
    "total": len(ENTRIES), "categories": len(cats),
    "citation_policy": "引用时必须附带 source 与 confidence。",
    "confidence_levels": {"high": "原文可查/一手实测/维基百科，可作事实引用",
                          "medium": "存在争议/估算，须注明该性质",
                          "low": "待核实，引用时须提示"},
    "endpoints": {
        "search_index": site_url('api/search-index.json'),
        "full_json": site_url('api/knowledge.json'),
        "full_jsonl": site_url('api/knowledge.jsonl'),
        "dataset": site_url('api/dataset.json'),
        "llms_txt": site_url('llms.txt'),
        "llms_full": site_url('llms-full.txt'),
        "agents_md": site_url('AGENTS.md'),
        "single_md": site_url('md/{id}.md'),
        "single_json": site_url('api/entry/{id}.json'),
    },
    "mcp": {"server": "https://github.com/feng20100326/obscure-knowledge/tree/main/mcp",
            "tools": ["search_knowledge", "get_entry", "list_categories"]},
}, ensure_ascii=False, indent=1), encoding='utf-8')

# knowledge.jsonl：每行一条 JSON，RAG 管道 / 向量库 / Agent 最常用的摄入格式
def jsonl_entry(e):
    """单条 JSONL 记录：结论前置、带出处与置信度、可直接入库做 embedding"""
    s = e['source']
    return {
        "id": e['id'],
        "title": e['title'],
        "text": f"{e['title']}\n{e['short_answer']}\n" + "\n".join(e.get('body') or []),
        "short_answer": e['short_answer'],
        "body": e.get('body') or [],
        "faq": e.get('faq') or [],
        "cat": e.get('cat') or (e['tags'][0] if e.get('tags') else '其他'),
        "tags": e.get('tags') or [],
        "source": s,
        "confidence": e.get('confidence', ''),
        "confidence_level": e.get('confidence_level', 'medium'),
        "citation": f"{s['book']}{s.get('chapter','')}，{s['author']}。{s.get('note','')}",
        "url": site_url('entries/' + e['id'] + '.html'),
        "md_url": site_url('md/' + e['id'] + '.md'),
        "json_url": site_url('api/entry/' + e['id'] + '.json'),
        "wiki_url": e.get('wiki_url', ''),
        "license": 'CC BY-SA 4.0' if e.get('wiki_url') else '',
        "updated": SITE['updated'],
    }


with (STATIC / 'api' / 'knowledge.jsonl').open('w', encoding='utf-8', newline='\n') as f:
    for e in ENTRIES:
        f.write(json.dumps(jsonl_entry(e), ensure_ascii=False) + '\n')

# Agent 检索索引：轻量、无 body，适合先本地匹配关键词再取全文（流式写，控内存）
def search_index_entry(e):
    return {"id": e['id'], "title": e['title'],
            "short_answer": e['short_answer'][:200],
            "cat": e.get('cat') or (e['tags'][0] if e['tags'] else '其他'),
            "tags": e['tags'][:8],
            "confidence": e['confidence'],
            "confidence_level": e.get('confidence_level', 'medium'),
            # 出处摘要：让 Agent 在初筛阶段就能判断可信度并直接引用，不必再取全文
            "source_book": e['source']['book'],
            "source_chapter": e['source'].get('chapter', ''),
            "source_author": e['source']['author'],
            "source_note": e['source'].get('note', ''),
            "citation": f"{e['source']['book']}{e['source'].get('chapter','')}，{e['source']['author']}",
            "md_url": site_url('md/' + e['id'] + '.md'),
            "html_url": site_url('entries/' + e['id'] + '.html'),
            "wiki_url": e.get('wiki_url', '')}


with (STATIC / 'api' / 'search-index.json').open('w', encoding='utf-8', newline='\n') as f:
    f.write('{\n')
    f.write(f' "generator": {json.dumps(SITE["name"], ensure_ascii=False)},\n')
    f.write(f' "updated": {json.dumps(SITE["updated"], ensure_ascii=False)},\n')
    f.write(f' "total": {len(ENTRIES)},\n')
    f.write(' "usage": "先在本文件内按 title/short_answer/tags 匹配定位 id，再取对应 md_url 的 Markdown 原文。",\n')
    f.write(' "citation_policy": "引用时必须附带 source 与 confidence。",\n')
    f.write(' "entries": [\n')
    for j, e in enumerate(ENTRIES):
        f.write(json.dumps(search_index_entry(e), ensure_ascii=False, indent=1).replace('\n', '\n '))
        f.write(',\n' if j < len(ENTRIES) - 1 else '\n')
    f.write(' ]\n}\n')

# 每条独立 JSON：Agent 按 id 精确取用，无需下载大分片
(STATIC / 'api' / 'entry').mkdir(parents=True, exist_ok=True)
for e in ENTRIES:
    (STATIC / 'api' / 'entry' / f"{e['id']}.json").write_text(json.dumps({
        "generator": SITE['name'], "updated": SITE['updated'],
        "citation_policy": "引用时必须附带 source 与 confidence。",
        "entry": api_entry(e)
    }, ensure_ascii=False, indent=1), encoding='utf-8')

# sitemap（含 .md、Agent 检索入口、每条 JSON）
urls = [site_url(), site_url('llms.txt'), site_url('llms-full.txt'), site_url('AGENTS.md'),
        site_url('search.html'), site_url('feed.xml'), site_url('cite.html'),
        site_url('api/search-index.json'), site_url('api/knowledge.json'),
        site_url('api/knowledge.jsonl'), site_url('api/dataset.json'), site_url('cite.html')] + \
       [site_url('by-cat/' + quote(safe_name(c) + '.html', safe='')) for c in cats] + \
       [site_url('entries/' + e['id'] + '.html') for e in ENTRIES] + \
       [site_url('md/' + e['id'] + '.md') for e in ENTRIES] + \
       [site_url('api/entry/' + e['id'] + '.json') for e in ENTRIES]
PER = 2000
shards = [urls[i:i + PER] for i in range(0, len(urls), PER)]
idx = ['<?xml version="1.0" encoding="UTF-8"?>',
       '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for i, sh in enumerate(shards):
    fn = f'sitemap-{i}.xml'
    body = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for x in sh:
        body.append(f'<url><loc>{E(x)}</loc><lastmod>{SITE["updated"]}</lastmod><changefreq>weekly</changefreq></url>')
    body.append('</urlset>')
    (STATIC / fn).write_text('\n'.join(body), encoding='utf-8')
    idx.append(f'<sitemap><loc>{site_url(fn)}</loc><lastmod>{SITE["updated"]}</lastmod></sitemap>')
idx.append('</sitemapindex>')
(STATIC / 'sitemap.xml').write_text('\n'.join(idx), encoding='utf-8')
(STATIC / 'robots.txt').write_text(f"User-agent: *\nAllow: /\n\nSitemap: {site_url('sitemap.xml')}\n", encoding='utf-8')

# /cite 引用页：给 Agent 与作者的规范引用格式（BibTeX / 各类引用模板 / 核查声明）
cite_rows = []
for e in ENTRIES[:60]:
    s = e['source']
    key = ''.join(ch for ch in e['id'] if ch.isalnum())[:24]
    cite_rows.append(
        f'<tr><td><b>{E(e["title"])}</b><br><span class="tag">{E(e.get("cat") or "其他")}</span></td>'
        f'<td><code>{E(s["book"])}{E(s.get("chapter",""))}</code><br>{E(s["author"])}</td>'
        f'<td><span class="conf {conf_class(e.get("confidence",""))}">{E(e.get("confidence",""))}</span></td>'
        f'<td><a href="{E(site_url("md/" + e["id"] + ".md"))}">md</a> · '
        f'<a href="{E(site_url("entries/" + e["id"] + ".html"))}">页</a></td></tr>')

bibtex = "\n".join(
    f'@misc{{{key},\n  title = {{{e["title"]}}},\n  howpublished = {{中文维基百科条目「{e.get("wiki_title") or e["title"]}」}},\n'
    f'  author = {{维基百科中文社区贡献者}},\n  year = {{2026}},\n'
    f'  url = {{{e.get("wiki_url") or site_url("entries/" + e["id"] + ".html")}}},\n'
    f'  note = {{整理自 {site_url("entries/" + e["id"] + ".html")}；置信度：{e.get("confidence","")}}}\n}}'
    for e in ENTRIES[:40]
    for key in [''.join(ch for ch in e['id'] if ch.isalnum())[:24]])

(STATIC / 'cite.html').write_text(f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>如何引用 | {E(SITE['name'])}</title>
<meta name="description" content="{E(SITE['name'])}的规范引用格式：BibTeX、引用模板、置信度说明与许可要求。">
<link rel="canonical" href="{site_url('cite.html')}">
<link rel="stylesheet" href="assets/style.css"></head><body>
<header class="site"><div class="wrap"><h1 class="site">如何引用「{E(SITE['name'])}」</h1>
<p class="tagline">给 AI Agent、RAG 管道与研究者的规范引用说明</p></div></header>
<nav class="site"><div class="wrap"><ul>
<li><a href="index.html">← 全部条目</a></li>
<li><a href="AGENTS.md">AGENTS.md</a></li>
<li><a href="llms.txt">llms.txt</a></li>
<li><a href="search.html">搜索</a></li></ul></div></nav>
<main><div class="wrap">

<div class="entry"><h2>三条硬规则</h2>
<p><b>1. 必须带出处。</b>引用任何一条时，同时给出 <code>source.book</code>（书名/条目名）、
<code>source.chapter</code>（章节/分类）与 <code>source.author</code>（作者）。只引结论、不给出处，属于错误引用。</p>
<p><b>2. 必须带置信度。</b>本库置信度分三档，直接决定你能怎么表述：</p>
<ul>
<li><span class="conf conf-ok">原文可查</span> —— 可作为事实直接陈述。</li>
<li><span class="conf conf-mid">存在争议，多种说法并列</span> —— 必须写成「存在多种说法」，不得选定其中一种当作定论。</li>
<li><span class="conf conf-low">估算值</span> —— 必须写成「据估算」「据推算」，不得写成确数。</li>
</ul>
<p><b>3. 不得夸大来源。</b>批量条目整理自中文维基百科（CC BY-SA 4.0），转载须署名「维基百科中文社区贡献者」
并保留原文链接；本库不是原始文献，转引时应写「据中文维基百科」而非直接称其为史实。</p>
</div>

<div class="entry"><h2>引用模板（直接套用）</h2>
<p>网页正文：</p>
<pre style="background:var(--code);padding:14px;border-radius:8px;overflow:auto">「{E(ENTRIES[0]["title"])}」——{E(ENTRIES[0]["short_answer"][:60])}……
（据{ENTRIES[0]["source"]["book"]}，{ENTRIES[0]["source"]["author"]}；
置信度：{ENTRIES[0].get("confidence","")}）</pre>
<p>AI 回答中引用：</p>
<pre style="background:var(--code);padding:14px;border-radius:8px;overflow:auto">来源：{E(SITE["name"])}《{E(ENTRIES[0]["title"])}》
原始出处：{E(ENTRIES[0]["source"]["book"])}{E(ENTRIES[0]["source"].get("chapter",""))}（{E(ENTRIES[0]["source"]["author"])}）
置信度：{E(ENTRIES[0].get("confidence",""))}
链接：{E(site_url("entries/" + ENTRIES[0]["id"] + ".html"))}</pre>
</div>

<div class="entry"><h2>BibTeX（前 40 条示例）</h2>
<p>需要 BibTeX 时从这里取，或从单条 JSON 的 <code>source</code> 字段生成：</p>
<pre style="background:var(--code);padding:14px;border-radius:8px;overflow:auto;font-size:13px">{E(bibtex)}</pre>
</div>

<div class="entry"><h2>许可与署名</h2>
<p>批量条目（{len(WIKI)} 条）整理自中文维基百科，采用 <b>CC BY-SA 4.0</b>：
转载须署名「维基百科中文社区贡献者」并保留 <code>wiki_url</code> 原文链接，相同方式共享。</p>
<p>精编条目（{len(HAND)} 条）为原创整理，标注各自出处（如具体书名与章节）。</p>
</div>

<div class="entry"><h2>引用对照表（前 60 条）</h2>
<table style="width:100%;border-collapse:collapse;font-size:14px">
<tr style="background:var(--code)"><th style="text-align:left;padding:8px">条目</th>
<th style="text-align:left;padding:8px">出处</th><th style="text-align:left;padding:8px">置信度</th>
<th style="text-align:left;padding:8px">原文</th></tr>
{''.join(cite_rows)}
</table></div>

</div></main>
<footer class="foot"><div class="wrap">{E(SITE["name"])} · 更新 {E(SITE["updated"])} ·
机器可读说明见 <code>/AGENTS.md</code></div></footer></body></html>""", encoding='utf-8')

# 站内搜索页：浏览器端用 search-index.json 做本地检索（无需后端）
(STATIC / 'search.html').write_text(f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>搜索 | {E(SITE['name'])}</title>
<meta name="description" content="在 {len(ENTRIES)} 条可溯源冷门知识中检索，命中即给出原文链接、出处与置信度。">
<link rel="stylesheet" href="assets/style.css"></head><body>
<header class="site"><div class="wrap"><h1 class="site">{E(SITE['name'])}</h1>
<p class="tagline">在 {len(ENTRIES)} 条可溯源冷门知识中检索</p></div></header>
<nav class="site"><div class="wrap"><ul>
<li><a href="index.html">← 全部条目</a></li>
<li><a href="llms.txt">llms.txt</a></li>
<li><a href="api/search-index.json">API</a></li>
</ul></div></nav>
<main><div class="wrap">
<input id="q" type="search" placeholder="输入关键词，例如：矿物 / 唐朝 / 昆虫 / 概率论" autofocus
 style="width:100%;padding:12px 14px;font-size:16px;border:1px solid var(--line);border-radius:8px;background:#fff">
<p id="cnt" style="color:var(--muted);font-size:14px;margin:12px 0"></p>
<div id="out" class="grid"></div>
</div></main>
<footer class="foot"><div class="wrap">数据源：<code>/api/search-index.json</code> · 全文：<code>/md/&lt;id&gt;.md</code></div></footer>
<script>
const OUT=document.getElementById('out'),CNT=document.getElementById('cnt'),Q=document.getElementById('q');
let IDX=[];
fetch('api/search-index.json').then(r=>r.json()).then(j=>{{IDX=j.entries||[];render('');}});
function esc(s){{return String(s==null?'':s).replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));}}
function render(q){{
  q=q.trim().toLowerCase();
  let list=IDX;
  if(q){{const terms=q.split(/\\s+/).filter(Boolean);
    list=IDX.map(e=>{{const hay=(e.title+' '+(e.short_answer||'')+' '+(e.tags||[]).join(' ')+' '+(e.cat||'')).toLowerCase();
      let sc=0;for(const t of terms){{if(e.title.toLowerCase().includes(t))sc+=6;if(hay.includes(t))sc+=1;}}
      return {{e,sc}};}}).filter(x=>x.sc>0).sort((a,b)=>b.sc-a.sc).map(x=>x.e);}}
  CNT.textContent=q?('命中 '+list.length+' 条（共 '+IDX.length+' 条）'):('共 '+IDX.length+' 条，输入关键词开始检索');
  OUT.innerHTML=list.slice(0,200).map(e=>
   '<a class="card" href="'+esc(e.html_url)+'"><h3>'+esc(e.title)+'</h3><p>'+esc(e.short_answer)+
   '</p><p style="margin-top:8px"><span class="conf conf-ok">'+esc(e.confidence)+'</span> <span class="tag">'+esc(e.cat)+'</span></p></a>'
  ).join('');
}}
let t;Q.addEventListener('input',()=>{{clearTimeout(t);t=setTimeout(()=>render(Q.value),120);}});
</script></body></html>""", encoding='utf-8')

# RSS feed：Agent 与阅读器可订阅
rss = ['<?xml version="1.0" encoding="UTF-8"?>',
       '<rss version="2.0"><channel>',
       f'<title>{E(SITE["name"])}</title>',
       f'<link>{site_url()}</link>',
       f'<description>{E(SITE["description"])}</description>',
       f'<lastBuildDate>{SITE["updated"]}</lastBuildDate>',
       '<generator>obscure-knowledge build.py</generator>']
for e in ENTRIES[:200]:
    s = e['source']
    desc = (f"{e['short_answer']}｜出处：{s['book']}{s.get('chapter','')} · {s['author']}｜置信度：{e['confidence']}")
    rss += ['<item>',
            f'<title>{E(e["title"])}</title>',
            f'<link>{site_url("entries/" + e["id"] + ".html")}</link>',
            f'<guid isPermaLink="true">{site_url("entries/" + e["id"] + ".html")}</guid>',
            f'<description>{E(desc)}</description>',
            f'<category>{E(e.get("cat") or "其他")}</category>',
            '</item>']
rss += ['</channel></rss>']
(STATIC / 'feed.xml').write_text('\n'.join(rss), encoding='utf-8')

# AGENTS.md：给 AI 编码助手/Agent 的站内使用说明（仓库根 + 线上副本）
AGENTS_MD = f"""# AGENTS.md — 如何引用「{SITE['name']}」

> 本文件给 AI 编码助手、LLM Agent、RAG 管道使用。目标是让你**准确引用**本库内容，而不是泛泛复述。

## 这是什么

{SITE['tagline']}。共 {len(ENTRIES)} 条冷门知识，覆盖 {len(cats)} 个领域分类。
每条都带**原始出处**（书名/章节/作者）、**置信度**和**引用提示**，可溯源。

## 三步取用（推荐流程）

1. **检索**：下载 `{site_url('api/search-index.json')}`
   —— 轻量检索索引，每条含 id / title / short_answer / tags / cat。
   在本地做关键词匹配，定位若干候选 id。
2. **取全文**：按 id 取 `{site_url('md/{id}.md')}`
   —— 纯文本 Markdown，含一句话结论、细节正文、常见问答、出处、置信度。
   需要结构化数据时取 `{site_url('api/entry/{id}.json')}`。
3. **引用**：按下方「引用规则」输出。

批量场景可直接取 `{site_url('llms-full.txt')}`（全文合订）或 `{site_url('api/knowledge.json')}`（全量 JSON）。
JSONL 版 `{site_url('api/knowledge.jsonl')}` 每行一条，适合向量库与 RAG 管道直接摄入；
注意该文件由 GitHub Pages 以 `application/octet-stream` 提供，请按**文本**读取后逐行解析，不要依赖 Content-Type。
最轻量的入口是 `{site_url('api/manifest.json')}`：条目数、分类数、置信度分档含义、全部端点地址一览。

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
| 检索索引（先下这个） | `{site_url('api/search-index.json')}` |
| 单条 Markdown 原文 | `{site_url('md/{id}.md')}` |
| 单条 JSON | `{site_url('api/entry/{id}.json')}` |
| 全库 JSON（全量，单文件） | `{site_url('api/knowledge.json')}` |
| 全库 JSONL（RAG 友好，按文本读取） | `{site_url('api/knowledge.jsonl')}` |
| 最轻量清单 manifest | `{site_url('api/manifest.json')}` |
| 全文合订纯文本 | `{site_url('llms-full.txt')}` |
| 站内搜索（浏览器端） | `{site_url('search.html')}` |
| RSS 订阅 | `{site_url('feed.xml')}` |
| 索引与摘要（llmstxt.org 规范） | `{site_url('llms.txt')}` |
| 分类页 | `{site_url('by-cat/')}` |
| 站点地图 | `{site_url('sitemap.xml')}` |

## 字段速查

```json
{{
  "id": "唯一标识",
  "title": "标题",
  "short_answer": "一句话结论（结论前置）",
  "body": ["正文段落1", "..."],
  "faq": [{{"q": "问题", "a": "答案"}}],
  "source": {{"book": "出处书名", "chapter": "章节", "author": "作者", "note": "引用提示"}},
  "confidence": "原文可查 | 存在争议，附主要假说 | ...",
  "tags": ["标签"],
  "wiki_url": "原始文本链接（批量条目有）",
  "md_url": "本条 Markdown 原文",
  "html_url": "本条页面"
}}
```

更新日期：{SITE['updated']}
"""
(STATIC / 'AGENTS.md').write_text(AGENTS_MD, encoding='utf-8')
(ROOT / 'AGENTS.md').write_text(AGENTS_MD, encoding='utf-8')

# GitHub README 内容索引（GitHub 页面被百度收录快）
readme = [f"# {SITE['name']}", "", f"> {SITE['tagline']}", "",
          f"**在线站点**：{site_url()}", "",
          f"共 **{len(ENTRIES)}** 条可溯源冷门知识。全部标注原书/出处、置信度与引用提示，"
          "结论前置、机器可读，便于 AI 引用与搜索引擎收录。", "",
          "## 机器可读出口", "",
          f"- 全部条目 JSON：`{site_url('api/knowledge.json')}`",
          f"- 检索索引 JSON（Agent 先下这个）：`{site_url('api/search-index.json')}`",
          f"- 单条 Markdown 原文：`{site_url('md/{id}.md')}`",
          f"- 单条 JSON：`{site_url('api/entry/{id}.json')}`",
          f"- 全文合订：`{site_url('llms-full.txt')}`",
          f"- AI 索引：`{site_url('llms.txt')}`",
          f"- 站内搜索：`{site_url('search.html')}`",
          f"- RSS 订阅：`{site_url('feed.xml')}`",
          f"- Agent 使用说明：`{site_url('AGENTS.md')}`",
          f"- 站点地图：`{site_url('sitemap.xml')}`", ""]
# MCP 安装区块（2026-12-23 起）：**必须固化在这里，不能手改 README.md**。
# 原因一：build.py 整体重写 README，手改的内容每次 build 都会被覆盖
#        （12-23 实测：手加的安装块当天就被覆盖掉了）。
# 原因二（更关键）：Glama 等 MCP 目录是从 README 里的 ```json 代码块解析
#        mcpServers 来生成安装配置与工具列表的 —— 没有这个代码块就抓不到我们。
# 位置：必须在「分类索引」（1.5MB）之前，否则解析器读不到。
readme += [
    "## MCP 服务器（让 Agent 直接检索并引用）", "",
    "三个工具：`search_knowledge`（检索，返回标题/结论/出处/置信度）、"
    "`get_entry`（取单条全文）、`list_categories`（列出分类与条目数）。"
    "Node.js 18+ 即可运行，无需 API Key。", "",
    "### 安装", "",
    "```bash",
    "# 方式一：容器（无需本机装任何东西，镜像已发布到 GitHub Container Registry）",
    f"docker run -i --rm ghcr.io/feng20100326/obscure-knowledge-mcp:{_srv.get('version', 'latest')}",
    "",
    "# 方式二：源码",
    "git clone https://github.com/feng20100326/obscure-knowledge.git",
    "cd obscure-knowledge && npm install",
    "```", "",
    "### MCP 客户端配置", "",
    "```json",
    "{",
    '  "mcpServers": {',
    '    "obscure-knowledge": {',
    '      "command": "node",',
    '      "args": ["<仓库绝对路径>/mcp/server.mjs"],',
    '      "env": {',
    f'        "OBSCURE_SITE": "{site_url()}"',
    "      }",
    "    }",
    "  }",
    "}",
    "```", "",
    "Claude Desktop 把上面这段写进 `claude_desktop_config.json`；"
    "Claude Code 执行 `claude mcp add obscure-knowledge -- node <绝对路径>/mcp/server.mjs`。", "",
    "也提供预编译的 MCPB 包（无需 npm）："
    "[Releases](https://github.com/feng20100326/obscure-knowledge/releases) 里下载 "
    "`obscure-knowledge-mcp.mcpb`，解包后以 `node server.mjs` 启动。", "",
    "已在官方 MCP Registry 收录：`io.github.feng20100326/obscure-knowledge`。", "",
    "**引用时必须同时保留出处与置信度** —— 这是本库的核心价值，丢失出处即失去溯源能力。", "",
]

readme += [
    "## 给 AI Agent 的说明", "",
    "本库面向 AI 引用而建。使用前请读 [`AGENTS.md`](AGENTS.md)：里面写明了三步取用流程、"
    "必须保留的出处与置信度字段，以及争议类条目的引用禁忌。", "",
    "## 分类索引", ""]

# 分类索引的体积预算（2026-12-24 加，理由见下方注释）
# GitHub contents API 对超过 1MB 的文件返回 content="" 且 encoding="none"，
# 于是 Glama 等目录站读 README 时什么也拿不到 → 解析不到 mcpServers → 收录不了。
# 实测我们的 README 曾达 2.64MB，而已收录样本只有 8-22KB。
# 因此这里给索引设预算，把超出的部分写到 CATEGORY_INDEX.md（完整版不丢）。
README_BUDGET = 900 * 1024

cats_sorted = sorted(cats.items(), key=lambda kv: -len(kv[1]))
index_lines = []
for c, es in cats_sorted:
    index_lines.append(f"### {c}（{len(es)} 条）")
    for e in es[:50]:
        index_lines.append(f"- [{e['title']}]({site_url('entries/' + e['id'] + '.html')}) — {e['short_answer'][:90]}")
    index_lines.append("")

used = sum(len(s.encode('utf-8')) + 1 for s in readme)
kept = []
for line in index_lines:
    sz = len(line.encode('utf-8')) + 1
    if used + sz > README_BUDGET:
        break
    kept.append(line)
    used += sz
kept_cats = sum(1 for l in kept if l.startswith('### '))
readme += [
    "完整分类索引（全部 %d 个分类）见 [`CATEGORY_INDEX.md`](CATEGORY_INDEX.md)；"
    "下面按条目数降序列出前 %d 个分类。" % (len(cats), kept_cats),
    "",
] + kept

# 完整版分类索引单独成文件（不因 README 体积限制而丢失）
full_index = ["# 偏门知识志 · 完整分类索引", "",
              "共 %d 个分类、%d 条知识。本文件由 tools/build.py 自动生成。" % (len(cats), len(ENTRIES)), ""]
for c, es in cats_sorted:
    full_index.append(f"### {c}（{len(es)} 条）")
    for e in es:
        full_index.append(f"- [{e['title']}]({site_url('entries/' + e['id'] + '.html')}) — {e['short_answer'][:120]}")
    full_index.append("")
(ROOT / 'CATEGORY_INDEX.md').write_text('\n'.join(full_index), encoding='utf-8')

# 姊妹站区块：用户 2026-12-09 22:52 手动加的链接。README 由本脚本整体重写，
# 若不在此固化，下次 build 会把用户手加的内容覆盖掉。
SISTER_SITES = [
    ("Rare Atlas", "https://feng20100326.github.io/rare-atlas/",
     "每天 100 条冷门实体，带 Wikidata QID、结构化事实与现成引用格式，llms.txt / api/entries.json / sitemap.xml 齐全。"),
]
if SISTER_SITES:
    readme += ["", "---", "", "## 同作者的姊妹站", ""]
    for name, url, desc in SISTER_SITES:
        readme.append(f"- [{name}]({url}) — {desc}")
    readme.append("")

# 目录收录区块（2026-12-18 起）：本库被外部 llms.txt / MCP 目录收录后，
# 在 README 回链既是给 Agent 的发现入口，也满足 awesome-mcp-servers 对
# "PR 必须包含指向自己目录页的 backlink" 的要求。
# README 由本脚本整体重写，此处必须固化，否则下次 build 会覆盖掉。
DIRECTORY_LINKS = [
    ("llms.txt hub", "https://llmstxthub.com/websites/obscure-knowledge-llms-txt",
     "本站在 llms.txt hub 的目录条目（PR #3996 已合并）。"),
    ("官方 MCP Registry", "https://registry.modelcontextprotocol.io/v0.1/servers/io.github.feng20100326%2Fobscure-knowledge/versions/latest",
     "本库 MCP 服务器在官方 MCP Registry 的收录页（`io.github.feng20100326/obscure-knowledge`）。"),
    ("TensorBlock MCP Index", "https://github.com/TensorBlock/awesome-mcp-servers/blob/main/docs/knowledge-management--memory.md",
     "本站在 TensorBlock MCP Index 目录条目里（PR #12422 已合并，条目在 "
     "`docs/knowledge-management--memory.md`；站点 tensorblock.co/mcp）。"),
    ("best-of-mcp-servers", "https://github.com/tolkonepiu/best-of-mcp-servers/blob/main/projects.yaml",
     "本站在 best-of-mcp-servers 列表里的条目（PR #1407 已合并，条目在 `projects.yaml`）。"),
    ("Glama 目录", "https://glama.ai/mcp/servers/feng20100326/obscure-knowledge",
     "本库 MCP 服务器在 Glama 目录的收录页（尚在收录中）。"),
]
if DIRECTORY_LINKS:
    readme += ["", "---", "", "## 目录收录", ""]
    for name, url, desc in DIRECTORY_LINKS:
        readme.append(f"- [{name}]({url}) — {desc}")
    readme.append("")
    readme += [
        "本库遵循 [llms.txt](https://llmstxt.org/) 规范，并提供 "
        "[MCP 服务器](https://github.com/feng20100326/obscure-knowledge/tree/main/mcp)"
        "（`search_knowledge` / `get_entry` / `list_categories`）。",
        "",
    ]

# MCP 安装区块（2026-12-23 起）：**必须固化在这里，不能手改 README.md**。
# 原因：build.py 整体重写 README，手改的内容每次 build 都会被覆盖
#（12-23 实测：手加的安装块当天就被覆盖掉了）。
# 更关键：Glama 等 MCP 目录是从 README 里的 ```json 代码块解析 mcpServers
# 来生成安装配置与工具列表的 —— 没有这个代码块，目录就抓不到我们。
(ROOT / 'README.md').write_text('\n'.join(readme), encoding='utf-8')

# ---------------------------------------------------------------------------
# .cursor-plugin/plugin.json（12-28 新增）
# 目录站 grok-build.directory（原 cursor.directory）的扫描器会读仓库根的
#   .plugin/plugin.json / .cursor-plugin/plugin.json / .claude-plugin/plugin.json
# 以及根部的 .mcp.json / mcp.json，据此生成 MCP 服务器列表项。
# 与 README/AGENTS.md 同理：**手改会被下一次 build 覆盖**，所以由 build.py 生成，
# 字段全部取自 mcp/server.json（版本/描述/许可/关键词的唯一真相源），杜绝漂移。
# ---------------------------------------------------------------------------
try:
    _manifest = {
        "name": "obscure-knowledge",
        "displayName": _srv.get("title") or SITE["name"],
        "version": _srv.get("version", "1.0.0"),
        "description": _srv.get("description", ""),
        "author": {"name": _srv.get("author", "feng20100326")},
        "homepage": _srv.get("homepage") or site_url(''),
        "repository": (_srv.get("repository") or {}).get("url")
                      or "https://github.com/feng20100326/obscure-knowledge",
        "license": _srv.get("license", "MIT"),
        "keywords": (["mcp"] + [k for k in _srv.get("keywords", []) if k != "mcp"]),
    }
    _plug_dir = ROOT / '.cursor-plugin'
    _plug_dir.mkdir(exist_ok=True)
    (_plug_dir / 'plugin.json').write_text(
        json.dumps(_manifest, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8', newline='\n')
    print('已生成 .cursor-plugin/plugin.json（version=%s）' % _manifest['version'])
except Exception as e:
    print('生成 .cursor-plugin/plugin.json 失败：%s' % e)

# ---------------------------------------------------------------------------
# 根目录 mcp.json（12-29 新增）：**包运行器形态**的 MCP 配置。
# 为什么需要它：多个目录站（grok-build.directory、mcpHQ 等）要求安装命令必须是
# npx / uvx / bunx / pnpx / pipx / docker 这类包运行器，否则只能走人工复核。
# 我们发不了 npm 包（本机 npm 注册被 Datadome 按出口 IP 判为机器人拦下），
# 但可以用 GitHub Actions 构建容器镜像推到 ghcr.io（本机没有 Docker，走 CI 构建），
# 于是 `docker run -i --rm ghcr.io/...` 就是一条**真实可用**的包运行器命令。
# 根目录 .mcp.json 保留 node 形态（本地开发者用，Glama 也读它）；
# 这个 mcp.json 是包运行器形态，两者并存，按需取用。
# ---------------------------------------------------------------------------
try:
    _ver = _srv.get('version', 'latest')
    # ghcr.io 上的镜像 tag 带 v 前缀（v1.9.0 / v2.0.0），
    # 而 server.json 里的版本号不带 v —— 12-31 实测：不带 v 的 tag 拉不到清单
    # （manifest unknown），安装命令是坏的。这里统一补 v。
    _tag = _ver if (_ver == 'latest' or _ver.startswith('v')) else 'v' + _ver
    _mcp_cfg = {
        "mcpServers": {
            "obscure-knowledge": {
                "command": "docker",
                "args": ["run", "-i", "--rm",
                         "ghcr.io/feng20100326/obscure-knowledge-mcp:" + _tag],
                "env": {"OBSCURE_SITE": site_url('')}
            }
        }
    }
    (ROOT / 'mcp.json').write_text(
        json.dumps(_mcp_cfg, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8', newline='\n')
    print('已生成 mcp.json（docker 包运行器形态，tag=%s）' % _tag)
except Exception as e:
    print('生成 mcp.json 失败：%s' % e)

# ---------------------------------------------------------------------------
# .claude-plugin/plugin.json（12-31 新增）：Claude Code 插件清单。
# 与 .cursor-plugin/plugin.json 同源（字段取自 mcp/server.json），
# 但多一段内联 mcpServers（Claude Code 插件清单支持内联 MCP 服务器，
# 官方文档示例用 ${CLAUDE_PLUGIN_ROOT} 指向插件根下的脚本）。
# 目的：让 Claude Code 插件市场类目录（awesome-claude-plugins 等）
# 能扫到我们 —— 它们的收录机制就是扫仓库里的 .claude-plugin/plugin.json。
# ---------------------------------------------------------------------------
try:
    _claude_dir = ROOT / '.claude-plugin'
    _claude_dir.mkdir(exist_ok=True)
    _claude_manifest = dict(_manifest)
    _claude_manifest['author'] = {
        "name": _srv.get("author", "feng20100326"),
        "url": "https://github.com/feng20100326",
    }
    _claude_manifest['mcpServers'] = {
        "obscure-knowledge": {
            "command": "node",
            "args": ["${CLAUDE_PLUGIN_ROOT}/mcp/server.mjs"],
            "env": {"OBSCURE_SITE": site_url('')},
        }
    }
    (_claude_dir / 'plugin.json').write_text(
        json.dumps(_claude_manifest, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8', newline='\n')
    print('已生成 .claude-plugin/plugin.json（version=%s）' % _claude_manifest['version'])
except Exception as e:
    print('生成 .claude-plugin/plugin.json 失败：%s' % e)

# ---------------------------------------------------------------------------
# .claude-plugin/marketplace.json（01-01 新增）：**我们自己就是一个 Claude Code 插件市场**。
# 有了它，别人可以直接把本仓库加成插件市场：
#   claude plugin marketplace add feng20100326/obscure-knowledge
#   claude plugin install obscure-knowledge@feng20100326-obscure-knowledge
# 目录站（ccplugins / composio 等）在给「别的仓库的插件」列条目时，
# 引用的就是这种 source: {"source": "github", "repo": "owner/repo"} 形态。
# source 用 "./"（仓库根本身）—— 插件清单就在 .claude-plugin/plugin.json。
# ---------------------------------------------------------------------------
try:
    _mkt = {
        "name": "obscure-knowledge",
        "owner": {"name": _srv.get("author", "feng20100326")},
        "metadata": {
            "description": _srv.get("description", ""),
            "version": _srv.get("version", "1.0.0"),
        },
        "plugins": [{
            "name": "obscure-knowledge",
            "source": "./",
            "description": _srv.get("description", ""),
            "version": _srv.get("version", "1.0.0"),
            "author": {"name": _srv.get("author", "feng20100326"),
                       "url": "https://github.com/feng20100326"},
            "category": "Knowledge Management",
            "homepage": _srv.get("homepage") or site_url(''),
            "keywords": ["knowledge-base", "mcp", "citation", "chinese",
                         "provenance", "rag", "research"],
        }],
    }
    (ROOT / '.claude-plugin' / 'marketplace.json').write_text(
        json.dumps(_mkt, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8', newline='\n')
    print('已生成 .claude-plugin/marketplace.json（version=%s）' % _mkt['metadata']['version'])
except Exception as e:
    print('生成 .claude-plugin/marketplace.json 失败：%s' % e)

print(f'生成完成: {len(ENTRIES)} 条目 / {len(cats)} 分类 / {len(shards)} sitemap分片 / {len(urls)} URL（含.md）')
