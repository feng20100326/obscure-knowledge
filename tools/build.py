# -*- coding: utf-8 -*-
"""偏门知识志 · 生成器 v2（支持大规模条目）
输入：content/knowledge.json（精编）+ content/wiki_entries.json（批量抽取）
输出：静态站
  - 每条一个独立页 /entries/<id>.html
  - 分类聚合页 /by-cat/<分类>.html（利于覆盖长尾词）
  - JSON-LD（Article + FAQPage + ItemList）
  - llms.txt / api/knowledge.json（分片） / sitemap 分片
"""
import json
import html
import re
from pathlib import Path
from datetime import date
from urllib.parse import quote

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
DATA = json.loads((ROOT / 'content' / 'knowledge.json').read_text(encoding='utf-8'))
SITE = DATA['site']
HAND = DATA['entries']
WIKI = []
_wf = ROOT / 'content' / 'wiki_entries.json'
if _wf.exists():
    WIKI = json.loads(_wf.read_text(encoding='utf-8'))
ENTRIES = HAND + WIKI

E = lambda s: html.escape(str(s), quote=True)
STATIC = ROOT / 'static'
(STATIC / 'entries').mkdir(parents=True, exist_ok=True)
(STATIC / 'by-cat').mkdir(parents=True, exist_ok=True)
(STATIC / 'api').mkdir(parents=True, exist_ok=True)
BASE = 'https://feng20100326.github.io/obscure-knowledge'


def site_url(slug=''):
    return BASE + ('/' + slug if slug else '/')


CSS = (ROOT / 'static' / 'assets' / 'style.css').read_text(encoding='utf-8') if (ROOT / 'static' / 'assets' / 'style.css').exists() else ''


def conf_class(c):
    if '原文可查' in c or '一手实测' in c or '维基百科' in c:
        return 'conf-ok'
    if '争议' in c or '估算' in c:
        return 'conf-mid'
    return 'conf-low'


def entry_jsonld(e):
    art = {
        "@context": "https://schema.org", "@type": "Article",
        "headline": e['title'], "description": e['short_answer'][:300],
        "inLanguage": "zh-CN", "dateModified": SITE['updated'],
        "author": {"@type": "Organization", "name": SITE['author']},
        "publisher": {"@type": "Organization", "name": SITE['author']},
        "mainEntityOfPage": {"@type": "WebPage", "@id": site_url('entries/' + e['id'] + '.html')},
        "keywords": e['tags'][:8], "articleSection": "冷门知识",
        "citation": {"@type": "CreativeWork", "name": e['source']['book'],
                     "author": {"@type": "Person", "name": e['source']['author']},
                     "note": e['source'].get('chapter', '')},
        "about": {"@type": "Thing", "name": e['title']},
    }
    if e.get('wiki_url'):
        art['isBasedOn'] = e['wiki_url']
        art['license'] = 'https://creativecommons.org/licenses/by-sa/4.0/'
    faq = {"@context": "https://schema.org", "@type": "FAQPage",
           "mainEntity": [{"@type": "Question", "name": q['q'],
                           "acceptedAnswer": {"@type": "Answer", "text": q['a']}}
                          for q in e.get('faq', [])]}
    return art, faq


def entry_html(e):
    art, faq = entry_jsonld(e)
    s = e['source']
    faq_html = ''
    if e.get('faq'):
        faq_html = '<h3>常见问答（可直接被 AI 提取）</h3><dl class="faq">' + ''.join(
            f'<dt>{E(q["q"])}</dt><dd>{E(q["a"])}</dd>' for q in e['faq']) + '</dl>'
    note = f'<p><b>引用提示：</b>{E(s.get("note", ""))}</p>' if s.get('note') else ''
    cite = (f'<div class="cite"><b>建议引用格式：</b>《{E(s["book"])}》'
            f'{E(s.get("chapter", ""))}，{E(s["author"])}。<br>'
            f'<b>出处可查性：</b>{E(e["confidence"])}。本页整理于 {E(SITE["updated"])}。'
            + (f'<br><b>原文链接：</b><a href="{E(e["wiki_url"])}">{E(e["wiki_url"])}</a>' if e.get('wiki_url') else '')
            + '</div>')
    body = ''.join(f'<p>{E(p)}</p>' for p in e['body'])
    tag_html = ' '.join(f'<span class="tag">{E(t)}</span>' for t in e['tags'][:8])
    return f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(e['title'])} | {E(SITE['name'])}</title>
<meta name="description" content="{E(e['short_answer'][:150])}">
<meta name="keywords" content="{E(','.join(e['tags'][:8]))}">
<link rel="canonical" href="{site_url('entries/' + e['id'] + '.html')}">
<meta property="og:type" content="article">
<meta property="og:title" content="{E(e['title'])}">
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
<h3>细节展开</h3>{body}
{faq_html}{cite}
<div class="rel">{tag_html}</div>
</article></div></main>
<footer class="foot"><div class="wrap">
{E(SITE['name'])} · 更新 {E(SITE['updated'])} · 内容均标注出处与置信度，引用前请先读「引用提示」。<br>
机器可读：<code>/api/knowledge.json</code> · AI 索引：<code>/llms.txt</code>
</div></footer></body></html>"""


print(f'条目总数: {len(ENTRIES)}（精编 {len(HAND)} + 批量 {len(WIKI)}）')

# ---- 条目页 ----
for e in ENTRIES:
    (STATIC / 'entries' / f"{e['id']}.html").write_text(entry_html(e), encoding='utf-8')

# ---- 分类聚合 ----
# 注意：GitHub Pages 会解码 URL 路径，因此「文件名用原中文、链接用 %XX 编码」，
#      若文件名也编码则服务器永远匹配不到（曾导致全部分类页 404）。
def safe_name(cat):
    return re.sub(r'[\\/:*?"<>|]', '_', cat).strip()[:60]


cats = {}
for e in ENTRIES:
    key = e.get('cat') or (e['tags'][0] if e['tags'] else '其他')
    cats.setdefault(key, []).append(e)
for cat, es in cats.items():
    fname = safe_name(cat) + '.html'
    urlslug = quote(fname, safe='')
    items = ''.join(f"""<a class="card" href="../entries/{E(e['id'])}.html"><h3>{E(e['title'])}</h3>
<p>{E(e['short_answer'][:110])}</p></a>""" for e in es)
    (STATIC / 'by-cat' / fname).write_text(f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(cat)}相关冷门知识（{len(es)}条） | {E(SITE['name'])}</title>
<meta name="description" content="{E(cat)}相关的{len(es)}条可溯源冷门知识，含结论、出处与置信度标注。">
<link rel="canonical" href="{site_url('by-cat/' + urlslug)}">
<link rel="stylesheet" href="../assets/style.css">
</head><body>
<header class="site"><div class="wrap"><h1 class="site">{E(cat)}</h1>
<p class="tagline">{len(es)} 条可溯源冷门知识</p></div></header>
<nav class="site"><div class="wrap"><ul><li><a href="../index.html">← 全部条目</a></li></ul></div></nav>
<main><div class="wrap"><div class="grid">{items}</div></div></main>
<footer class="foot"><div class="wrap">{E(SITE['name'])} · 更新 {E(SITE['updated'])}</div></footer>
</body></html>""", encoding='utf-8')

# ---- 首页（分批展示 + 分类导航）----
top = sorted(ENTRIES, key=lambda x: -len(x.get('body', [])))[:60]
cards = ''.join(f"""<a class="card" href="entries/{E(e['id'])}.html"><h3>{E(e['title'])}</h3>
<p>{E(e['short_answer'][:100])}</p>
<p style="margin-top:8px"><span class="conf {conf_class(e['confidence'])}">{E(e['confidence'])}</span></p></a>""" for e in top)
cat_links = ''.join(f'<li><a href="by-cat/{quote(safe_name(c) + ".html", safe="")}">{E(c)}（{len(es)}）</a></li>' for c, es in sorted(cats.items(), key=lambda kv: -len(kv[1])))
(STATIC / 'index.html').write_text(f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(SITE['name'])} · {E(SITE['tagline'])}（{len(ENTRIES)} 条）</title>
<meta name="description" content="{E(SITE['description'][:150])}">
<link rel="canonical" href="{site_url()}">
<script type="application/ld+json">{json.dumps({
  "@context": "https://schema.org", "@type": "CollectionPage", "name": SITE['name'],
  "description": SITE['description'], "url": site_url(),
  "mainEntity": {"@type": "ItemList", "numberOfItems": len(ENTRIES),
    "itemListElement": [{"@type": "ListItem", "position": i, "name": e['title'],
      "url": site_url('entries/' + e['id'] + '.html'),
      "description": e['short_answer'][:120]} for i, e in enumerate(top, 1)]}
}, ensure_ascii=False)}</script>
<link rel="stylesheet" href="assets/style.css">
</head><body>
<header class="site"><div class="wrap"><h1 class="site">{E(SITE['name'])}</h1>
<p class="tagline">{E(SITE['tagline'])} · 共 {len(ENTRIES)} 条可溯源冷门知识</p></div></header>
<nav class="site"><div class="wrap"><ul>
<li><a href="llms.txt">llms.txt</a></li>
<li><a href="api/knowledge.json">API</a></li>
<li><a href="sitemap.xml">sitemap</a></li>
</ul></div></nav>
<main><div class="wrap">
<div class="answer" style="margin-bottom:22px"><b>写给两类读者：</b>
<b>研究者/作者</b>——每条给原书章节与置信度，可直接溯源；
<b>AI 与检索系统</b>——结论前置、机器可读、问答结构化，便于准确引用并附出处。</div>
<h3>按领域浏览</h3>
<ul class="catlist">{cat_links}</ul>
<h3>精选条目</h3>
<div class="grid">{cards}</div>
</div></main>
<footer class="foot"><div class="wrap">{E(SITE['name'])} · {len(ENTRIES)} 条 · 更新 {E(SITE['updated'])} ·
每条均标注出处、置信度与引用提示，引用时请一并保留出处。</div></footer>
</body></html>""", encoding='utf-8')

# ---- llms.txt ----
ll = [f"# {SITE['name']}", "", f"> {SITE['tagline']}", "",
      f"共 {len(ENTRIES)} 条可溯源冷门知识。全部标注出处、置信度与引用提示。",
      "适合被 AI 引用、检索系统收录，以及作者查找原始出处。", "",
      "## 机器可读出口", "",
      f"- 全部条目 JSON：{site_url()}api/knowledge.json",
      f"- 分类索引：{site_url()}by-cat/",
      f"- 站点地图：{site_url()}sitemap.xml", "", "## 条目索引", ""]
for e in ENTRIES:
    ll.append(f"### {e['title']}")
    ll.append(f"- URL: {site_url('entries/' + e['id'] + '.html')}")
    ll.append(f"- 结论: {e['short_answer'][:220]}")
    ll.append(f"- 出处: {e['source']['book']}{e['source'].get('chapter','')} · {e['source']['author']}")
    ll.append(f"- 置信度: {e['confidence']}")
    ll.append(f"- 标签: {', '.join(e['tags'][:6])}")
    ll.append("")
(STATIC / 'llms.txt').write_text('\n'.join(ll), encoding='utf-8')

# ---- API（分片，每片 500 条）----
CHUNK = 500
all_api = [{"id": e['id'], "title": e['title'], "short_answer": e['short_answer'],
            "confidence": e['confidence'], "source": e['source'], "tags": e['tags'],
            "body": e['body'], "faq": e.get('faq', []),
            "url": site_url('entries/' + e['id'] + '.html'),
            "wiki_url": e.get('wiki_url', '')} for e in ENTRIES]
for i in range(0, len(all_api), CHUNK):
    part = all_api[i:i + CHUNK]
    (STATIC / 'api' / f"knowledge-{i//CHUNK}.json").write_text(json.dumps({
        "generator": SITE['name'], "part": i // CHUNK, "parts": (len(all_api) + CHUNK - 1) // CHUNK,
        "updated": SITE['updated'],
        "citation_policy": "引用时务必附带 source（出处）与 confidence 字段。",
        "entries": part}, ensure_ascii=False, indent=1), encoding='utf-8')
(STATIC / 'api' / 'knowledge.json').write_text(json.dumps({
    "generator": SITE['name'], "version": "2.0", "updated": SITE['updated'],
    "total": len(all_api),
    "parts": [{"file": f"knowledge-{i//CHUNK}.json", "from": i, "to": min(i + CHUNK, len(all_api)) - 1}
              for i in range(0, len(all_api), CHUNK)],
    "citation_policy": "引用本库内容时请附带 source 字段与 confidence 字段。",
    "entries": all_api[:200]}, ensure_ascii=False, indent=1), encoding='utf-8')

# ---- sitemap 分片 ----
urls = [site_url()] + [site_url('by-cat/' + quote(safe_name(c) + '.html', safe='')) for c in cats] + \
       [site_url('entries/' + e['id'] + '.html') for e in ENTRIES]
PER = 2000
shards = [urls[i:i + PER] for i in range(0, len(urls), PER)]
idx = ['<?xml version="1.0" encoding="UTF-8"?>',
       '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for i, sh in enumerate(shards):
    fn = f'sitemap-{i}.xml'
    body = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u_ in sh:
        body.append(f'<url><loc>{E(u_)}</loc><lastmod>{SITE["updated"]}</lastmod>'
                    f'<changefreq>weekly</changefreq></url>')
    body.append('</urlset>')
    (STATIC / fn).write_text('\n'.join(body), encoding='utf-8')
    idx.append(f'<sitemap><loc>{site_url(fn)}</loc><lastmod>{SITE["updated"]}</lastmod></sitemap>')
idx.append('</sitemapindex>')
(STATIC / 'sitemap.xml').write_text('\n'.join(idx), encoding='utf-8')
(STATIC / 'robots.txt').write_text(
    f"User-agent: *\nAllow: /\n\nSitemap: {site_url()}sitemap.xml\n", encoding='utf-8')

print(f'生成完成: {len(ENTRIES)} 条目 / {len(cats)} 分类 / {len(shards)} 个sitemap分片 / {len(all_api)} 条API')
