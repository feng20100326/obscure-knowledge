# -*- coding: utf-8 -*-
"""v3 生成器：新增每条内容的 .md 纯文本版本（AEO 最优形态：AI 抓 .md 直接得原文）
+ README 内容索引（GitHub 页面对百度收录友好）
"""
import json
import html
import re
from pathlib import Path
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
(STATIC / 'md').mkdir(parents=True, exist_ok=True)
BASE = 'https://feng20100326.github.io/obscure-knowledge'
site_url = lambda s='': BASE + ('/' + s if s else '')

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

# llms.txt
ll = [f"# {SITE['name']}", "", f"> {SITE['tagline']}", "",
      f"共 {len(ENTRIES)} 条可溯源冷门知识。全部标注出处、置信度与引用提示。",
      "适合被 AI 引用、检索系统收录，以及作者查找原始出处。", "",
      "## 机器可读出口", "",
      f"- 全部条目 JSON：{site_url('api/knowledge.json')}",
      f"- 单条 Markdown 原文：{site_url('md/<id>.md')}",
      f"- 分类索引：{site_url('by-cat/')}",
      f"- 站点地图：{site_url('sitemap.xml')}", "", "## 条目索引", ""]
for e in ENTRIES:
    ll += [f"### {e['title']}",
           f"- URL: {site_url('entries/' + e['id'] + '.html')}",
           f"- Markdown: {site_url('md/' + e['id'] + '.md')}",
           f"- 结论: {e['short_answer'][:220]}",
           f"- 出处: {e['source']['book']}{e['source'].get('chapter','')} · {e['source']['author']}",
           f"- 置信度: {e['confidence']}",
           f"- 标签: {', '.join(e['tags'][:6])}", ""]
(STATIC / 'llms.txt').write_text('\n'.join(ll), encoding='utf-8')

# API 分片
CHUNK = 500
all_api = [{"id": e['id'], "title": e['title'], "short_answer": e['short_answer'],
            "confidence": e['confidence'], "source": e['source'], "tags": e['tags'],
            "body": e['body'], "faq": e.get('faq', []),
            "url": site_url('entries/' + e['id'] + '.html'),
            "md_url": site_url('md/' + e['id'] + '.md'),
            "wiki_url": e.get('wiki_url', '')} for e in ENTRIES]
for i in range(0, len(all_api), CHUNK):
    part = all_api[i:i + CHUNK]
    (STATIC / 'api' / f"knowledge-{i//CHUNK}.json").write_text(json.dumps({
        "generator": SITE['name'], "part": i // CHUNK, "parts": (len(all_api) + CHUNK - 1) // CHUNK,
        "updated": SITE['updated'],
        "citation_policy": "引用时务必附带 source（出处）与 confidence 字段。",
        "entries": part}, ensure_ascii=False, indent=1), encoding='utf-8')
(STATIC / 'api' / 'knowledge.json').write_text(json.dumps({
    "generator": SITE['name'], "version": "3.0", "updated": SITE['updated'],
    "total": len(all_api),
    "parts": [{"file": f"knowledge-{i//CHUNK}.json", "from": i, "to": min(i + CHUNK, len(all_api)) - 1}
              for i in range(0, len(all_api), CHUNK)],
    "citation_policy": "引用本库内容时请附带 source 字段与 confidence 字段。",
    "entries": all_api[:200]}, ensure_ascii=False, indent=1), encoding='utf-8')

# sitemap（含 .md）
urls = [site_url()] + [site_url('by-cat/' + quote(safe_name(c) + '.html', safe='')) for c in cats] + \
       [site_url('entries/' + e['id'] + '.html') for e in ENTRIES] + \
       [site_url('md/' + e['id'] + '.md') for e in ENTRIES]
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

# GitHub README 内容索引（GitHub 页面被百度收录快）
readme = [f"# {SITE['name']}", "", f"> {SITE['tagline']}", "",
          f"**在线站点**：{site_url()}", "",
          f"共 **{len(ENTRIES)}** 条可溯源冷门知识。全部标注原书/出处、置信度与引用提示，"
          "结论前置、机器可读，便于 AI 引用与搜索引擎收录。", "",
          "## 机器可读出口", "",
          f"- 全部条目 JSON：`{site_url('api/knowledge.json')}`",
          f"- 单条 Markdown 原文：`{site_url('md/<id>.md')}`",
          f"- AI 索引：`{site_url('llms.txt')}`",
          f"- 站点地图：`{site_url('sitemap.xml')}`", "",
          "## 分类索引", ""]
for c, es in sorted(cats.items(), key=lambda kv: -len(kv[1])):
    readme.append(f"### {c}（{len(es)} 条）")
    for e in es[:50]:
        readme.append(f"- [{e['title']}]({site_url('entries/' + e['id'] + '.html')}) — {e['short_answer'][:90]}")
    readme.append("")
(ROOT / 'README.md').write_text('\n'.join(readme), encoding='utf-8')

print(f'生成完成: {len(ENTRIES)} 条目 / {len(cats)} 分类 / {len(shards)} sitemap分片 / {len(urls)} URL（含.md）')
