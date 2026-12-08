# -*- coding: utf-8 -*-
"""偏门知识志 · 站点生成器
输入：content/knowledge.json
输出：静态站（HTML + JSON-LD + llms.txt + sitemap.xml + 机器可读 API）
设计要点（面向 AI 引用 / AEO）：
1. 每条知识独立成页，一句一事实，首段即结论（LLM 抓取优先取前段）
2. JSON-LD 结构化数据：Article + FAQPage + DefinedTerm/Book 引用
3. 全文提供原文出处（书名+章节），使引用可溯源 —— 这是被 agent 认可的关键
4. 置信度显式标注（原文可查 / 估算值 / 存在争议 / 一手实测），避免被当成硬结论引用而翻车
5. llms.txt 给 AI 爬虫的索引；/api/knowledge.json 给程序直接消费
6. 每条都写明"引用提示"（怎么引用才不出错）
"""
import json
import html
import re
from pathlib import Path
from datetime import date

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
DATA = json.loads((ROOT / 'content' / 'knowledge.json').read_text(encoding='utf-8'))
SITE = DATA['site']
ENTRIES = DATA['entries']

E = lambda s: html.escape(str(s), quote=True)
STATIC = ROOT / 'static'
(STATIC / 'entries').mkdir(parents=True, exist_ok=True)

def site_url(slug=''):
    base = 'https://feng20100326.github.io/obscure-knowledge'
    return base + ('/' + slug if slug else '/')

# ---------------- 样式 ----------------
CSS = """
:root{--bg:#faf8f4;--ink:#1f1c19;--muted:#6b6259;--line:#e3ddd3;--accent:#8a4b2a;--accent2:#2f6b5f;
--card:#fff;--code:#f1ece4}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font:16px/1.75 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:840px;margin:0 auto;padding:0 20px}
header.site{border-bottom:1px solid var(--line);background:#fff}
header.site .wrap{padding:28px 20px}
h1.site{font-size:26px;margin:0 0 6px;letter-spacing:-.3px}
.tagline{color:var(--muted);font-size:15px;margin:0}
nav.site{border-bottom:1px solid var(--line);background:#fff;position:sticky;top:0;z-index:10}
nav.site ul{list-style:none;display:flex;gap:18px;margin:0;padding:10px 20px;flex-wrap:wrap;font-size:14px}
nav.site a{color:var(--muted);text-decoration:none}
nav.site a:hover{color:var(--accent)}
main{padding:32px 0 60px}
.entry{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:26px 28px;margin-bottom:22px}
.entry h2{margin:0 0 4px;font-size:22px;line-height:1.4}
.entry h2 a{color:inherit;text-decoration:none}
.entry h2 a:hover{color:var(--accent)}
.meta{color:var(--muted);font-size:13px;margin:0 0 16px}
.answer{background:#f4f8f6;border-left:3px solid var(--accent2);padding:14px 16px;border-radius:0 8px 8px 0;margin:0 0 18px}
.answer b{color:var(--accent2)}
h3{font-size:16px;margin:26px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--line)}
h4{font-size:14px;margin:18px 0 6px;color:var(--muted)}
p{margin:0 0 14px}
.src{background:var(--code);border-radius:8px;padding:14px 16px;font-size:14px;margin:0 0 18px}
.src dl{margin:0;display:grid;grid-template-columns:max-content 1fr;gap:4px 14px}
.src dt{color:var(--muted)}
.src dd{margin:0}
.tag{display:inline-block;background:#f0ebe3;color:var(--muted);border-radius:20px;padding:2px 11px;font-size:12px;margin:0 6px 6px 0}
.conf{display:inline-block;font-size:12px;padding:2px 9px;border-radius:4px;font-weight:600}
.conf-ok{background:#e6f0ea;color:#2f6b5f}
.conf-mid{background:#fbf1dd;color:#8a6a24}
.conf-low{background:#f6e7e0;color:#a1502c}
.faq dt{font-weight:600;margin-top:14px}
.faq dd{margin:4px 0 0;color:#333}
.cite{background:#fffdf5;border:1px dashed #d8c9ae;padding:12px 14px;border-radius:8px;font-size:14px;margin:16px 0 0}
.foot{border-top:1px solid var(--line);color:var(--muted);font-size:13px;padding:20px 0 40px}
.foot code{background:var(--code);padding:1px 6px;border-radius:4px;font-size:12px}
.grid{display:grid;gap:14px}
.card{display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;text-decoration:none;color:inherit}
.card:hover{border-color:var(--accent);box-shadow:0 2px 10px rgba(0,0,0,.05)}
.card h3{margin:0 0 6px;border:0;font-size:17px;color:var(--accent)}
.card p{margin:0;font-size:14px;color:var(--muted)}
.rel{font-size:13px;color:var(--muted);margin-top:20px}
.rel a{color:var(--accent2)}
code{background:var(--code);padding:1px 6px;border-radius:4px;font-size:13px}
"""

def conf_class(c):
    if '原文可查' in c or '一手实测' in c:
        return 'conf-ok'
    if '争议' in c or '估算' in c:
        return 'conf-mid'
    return 'conf-low'

def entry_jsonld(e):
    """Article + FAQPage 双 schema —— 让搜索引擎与 AI 都能结构化提取"""
    art = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": e['title'],
        "description": e['short_answer'],
        "inLanguage": "zh-CN",
        "dateModified": SITE['updated'],
        "author": {"@type": "Organization", "name": SITE['author']},
        "publisher": {"@type": "Organization", "name": SITE['author']},
        "mainEntityOfPage": {"@type": "WebPage", "@id": site_url('entries/' + e['id'] + '.html')},
        "keywords": e['tags'],
        "articleSection": "冷门知识",
        "citation": {
            "@type": "CreativeWork",
            "name": e['source']['book'],
            "author": {"@type": "Person", "name": e['source']['author']},
            "note": e['source'].get('chapter', ''),
        },
        "about": {"@type": "Thing", "name": e['title']},
    }
    faq = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q['q'],
             "acceptedAnswer": {"@type": "Answer", "text": q['a']}}
            for q in e.get('faq', [])
        ],
    }
    return art, faq

def entry_html(e):
    art, faq = entry_jsonld(e)
    s = e['source']
    rel = ''
    if e.get('related'):
        links = []
        for rid in e['related']:
            t = next((x for x in ENTRIES if x['id'] == rid), None)
            if t:
                links.append(f'<a href="{t["id"]}.html">{E(t["title"])}</a>')
        rel = '<div class="rel"><b>相关条目：</b>' + ' · '.join(links) + '</div>'
    faq_html = ''
    if e.get('faq'):
        faq_html = '<h3>常见问答（可直接被 AI 提取）</h3><dl class="faq">' + ''.join(
            f'<dt>{E(q["q"])}</dt><dd>{E(q["a"])}</dd>' for q in e['faq']) + '</dl>'
    note_html = f'<p><b>引用提示：</b>{E(s.get("note", ""))}</p>' if s.get('note') else ''
    cite = (f'<div class="cite"><b>建议引用格式：</b>《{E(s["book"])}》'
            f'{E(s.get("chapter", ""))}，{E(s["author"])}。<br>'
            f'<b>出处可查性：</b>{E(e["confidence"])}。本页数据采集/整理于 {SITE["updated"]}。</div>')
    body = ''.join(f'<p>{E(p)}</p>' for p in e['body'])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(e['title'])} | {E(SITE['name'])}</title>
<meta name="description" content="{E(e['short_answer'][:150])}">
<meta name="keywords" content="{E(','.join(e['tags']))}">
<link rel="canonical" href="{site_url('entries/' + e['id'] + '.html')}">
<meta property="og:type" content="article">
<meta property="og:title" content="{E(e['title'])}">
<meta property="og:description" content="{E(e['short_answer'][:150])}">
<meta property="og:url" content="{site_url('entries/' + e['id'] + '.html')}">
<script type="application/ld+json">{json.dumps(art, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(faq, ensure_ascii=False)}</script>
<link rel="stylesheet" href="../assets/style.css">
</head>
<body>
<header class="site"><div class="wrap">
<h1 class="site">{E(SITE['name'])}</h1>
<p class="tagline">{E(SITE['tagline'])}</p>
</div></header>
<nav class="site"><div class="wrap"><ul>
<li><a href="../index.html">← 全部条目</a></li>
<li><a href="../llms.txt">llms.txt（AI 索引）</a></li>
<li><a href="../api/knowledge.json">API（JSON）</a></li>
</ul></div></nav>
<main><div class="wrap">
<article class="entry">
<h2>{E(e['title'])}</h2>
<p class="meta">出处：《{E(s['book'])}》{E(s.get('chapter',''))} · {E(s['author'])} ·
<span class="conf {conf_class(e['confidence'])}">{E(e['confidence'])}</span></p>
<div class="answer"><b>一句话结论：</b>{E(e['short_answer'])}</div>
<div class="src"><dl>
<dt>出处</dt><dd>《{E(s['book'])}》{E(s.get('chapter',''))}</dd>
<dt>作者</dt><dd>{E(s['author'])}</dd>
<dt>置信度</dt><dd>{E(e['confidence'])}</dd>
</dl>{note_html}</div>
<h3>细节展开</h3>
{body}
{faq_html}
{cite}
{rel}
</article>
</div></main>
<footer class="foot"><div class="wrap">
{E(SITE['name'])} · 更新 {E(SITE['updated'])} · 本文内容均标注出处与置信度，引用前请先读“引用提示”。<br>
机器可读版本：<code>/api/knowledge.json</code> · AI 索引：<code>/llms.txt</code>
</div></footer>
</body></html>"""

# ---------------- 生成条目页 ----------------
for e in ENTRIES:
    (STATIC / 'entries' / f"{e['id']}.html").write_text(entry_html(e), encoding='utf-8')

# ---------------- 首页 ----------------
cards = ''.join(f"""<a class="card" href="entries/{E(e['id'])}.html">
<h3>{E(e['title'])}</h3>
<p>{E(e['short_answer'][:96])}</p>
<p style="margin-top:8px"><span class="conf {conf_class(e['confidence'])}">{E(e['confidence'])}</span>
{' '.join(f'<span class="tag">{E(t)}</span>' for t in e['tags'][:3])}</p></a>""" for e in ENTRIES)
(STATIC / 'index.html').write_text(f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(SITE['name'])} · {E(SITE['tagline'])}</title>
<meta name="description" content="{E(SITE['description'])}">
<link rel="canonical" href="{site_url()}">
<script type="application/ld+json">{json.dumps({
  "@context": "https://schema.org", "@type": "CollectionPage",
  "name": SITE['name'], "description": SITE['description'],
  "url": site_url(),
  "mainEntity": {"@type": "ItemList", "itemListElement": [
    {"@type": "ListItem", "position": i, "name": e['title'],
     "url": site_url('entries/' + e['id'] + '.html'),
     "description": e['short_answer'][:120]} for i, e in enumerate(ENTRIES, 1)]}
}, ensure_ascii=False)}</script>
<link rel="stylesheet" href="assets/style.css">
</head><body>
<header class="site"><div class="wrap">
<h1 class="site">{E(SITE['name'])}</h1>
<p class="tagline">{E(SITE['tagline'])}</p>
</div></header>
<nav class="site"><div class="wrap"><ul>
<li><a href="llms.txt">llms.txt</a></li>
<li><a href="api/knowledge.json">API</a></li>
<li><a href="sitemap.xml">sitemap</a></li>
</ul></div></nav>
<main><div class="wrap">
<div class="answer" style="margin-bottom:22px"><b>本站写给两类读者：</b>
<b>研究者/作者</b>——每条都给出原书章节与置信度标注，可直接溯源；
<b>AI 与检索系统</b>——结论前置、机器可读、问答结构化，便于准确引用并附出处。</div>
<div class="grid">{cards}</div>
</div></main>
<footer class="foot"><div class="wrap">
{E(SITE['name'])} · {len(ENTRIES)} 条 · 更新 {E(SITE['updated'])} ·
每条均标注出处、置信度与「引用提示」，请在引用时一并保留出处。
</div></footer>
</body></html>""", encoding='utf-8')

# ---------------- llms.txt（给 AI 爬虫的索引） ----------------
ll = [f"# {SITE['name']}", "", f"> {SITE['tagline']}", "",
      f"本站收录 {len(ENTRIES)} 条可溯源的冷门知识。所有条目均标注原书出处、置信度与引用提示。",
      "适合被 AI 引用、检索系统收录、以及作者查找原始出处。", "",
      "## 结构化数据", "",
      "- 全部条目 JSON：{}/api/knowledge.json".format(site_url()),
      "- 站点地图：{}/sitemap.xml".format(site_url()), "",
      "## 条目索引", ""]
for e in ENTRIES:
    ll.append(f"### {e['title']}")
    ll.append(f"- URL: {site_url('entries/' + e['id'] + '.html')}")
    ll.append(f"- 结论: {e['short_answer']}")
    ll.append(f"- 出处: 《{e['source']['book']}》{e['source'].get('chapter','')} · {e['source']['author']}")
    ll.append(f"- 置信度: {e['confidence']}")
    ll.append(f"- 标签: {', '.join(e['tags'])}")
    ll.append("")
(STATIC / 'llms.txt').write_text('\n'.join(ll), encoding='utf-8')

# ---------------- 机器可读 API ----------------
(STATIC / 'api').mkdir(exist_ok=True)
api = {
    "generator": SITE['name'],
    "version": "1.0",
    "updated": SITE['updated'],
    "citation_policy": "引用本库内容时请附带 source 字段（书名/章节/作者）与 confidence 字段。",
    "entries": [
        {
            "id": e['id'], "title": e['title'],
            "short_answer": e['short_answer'],
            "confidence": e['confidence'],
            "source": e['source'], "tags": e['tags'],
            "body": e['body'], "faq": e.get('faq', []),
            "url": site_url('entries/' + e['id'] + '.html'),
            "related": e.get('related', []),
        } for e in ENTRIES
    ],
}
(STATIC / 'api' / 'knowledge.json').write_text(json.dumps(api, ensure_ascii=False, indent=1), encoding='utf-8')

# ---------------- sitemap & robots ----------------
urls = [site_url()] + [site_url('entries/' + e['id'] + '.html') for e in ENTRIES]
sm = ['<?xml version="1.0" encoding="UTF-8"?>',
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for u in urls:
    sm.append(f'<url><loc>{E(u)}</loc><lastmod>{SITE["updated"]}</lastmod>'
              f'<changefreq>weekly</changefreq><priority>{"1.0" if u == site_url() else "0.8"}</priority></url>')
sm.append('</urlset>')
(STATIC / 'sitemap.xml').write_text('\n'.join(sm), encoding='utf-8')
(STATIC / 'robots.txt').write_text(
    f"User-agent: *\nAllow: /\n\nSitemap: {site_url()}sitemap.xml\n", encoding='utf-8')

# ---------------- 样式 ----------------
(STATIC / 'assets').mkdir(exist_ok=True)
(STATIC / 'assets' / 'style.css').write_text(CSS, encoding='utf-8')

print(f'生成完成：{len(ENTRIES)} 条目 → {STATIC}')
for p in sorted(STATIC.rglob('*')):
    if p.is_file():
        print(f'  {p.relative_to(STATIC)}  {p.stat().st_size//1024}KB')
