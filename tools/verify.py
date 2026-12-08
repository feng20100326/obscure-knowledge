import urllib.request as u
import re
import json

B = 'http://127.0.0.1:8765'
html = u.urlopen(B + '/entries/hlm-jiageng.html', timeout=8).read().decode('utf-8')

print('=== AEO 关键元素检查 ===')
checks = [
    ('title 标签', r'<title>(.+?)</title>'),
    ('meta description', r'<meta name="description" content="([^"]+)"'),
    ('canonical', r'<link rel="canonical" href="([^"]+)"'),
    ('og:title', r'<meta property="og:title" content="([^"]+)"'),
    ('keywords', r'<meta name="keywords" content="([^"]+)"'),
]
for name, pat in checks:
    m = re.search(pat, html)
    print(f'  {"✅" if m else "❌"} {name}: {(m.group(1)[:70] if m else "缺失")}')

# JSON-LD 解析
lds = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
print(f'\n  JSON-LD 块数: {len(lds)}')
for block in lds:
    try:
        d = json.loads(block)
        t = d.get('@type')
        print(f'  ✅ 合法JSON-LD @type={t}')
        if t == 'Article':
            print(f'     headline: {d.get("headline","")[:50]}')
            print(f'     citation: {d.get("citation",{}).get("name","")} | {d.get("citation",{}).get("note","")[:40]}')
        if t == 'FAQPage':
            print(f'     FAQ 条数: {len(d.get("mainEntity",[]))}')
    except Exception as e:
        print(f'  ❌ JSON-LD 解析失败: {e}')

# 结论前置检查（前 600 字符内是否含结论）
head = re.sub(r'<[^>]+>', ' ', html[:2600])
head = re.sub(r'\s+', ' ', head)
print(f'\n  结论前置: {"✅" if "一句话结论" in head else "❌"}')
print(f'  置信度标注: {"✅" if "置信度" in html else "❌"}')
print(f'  引用格式说明: {"✅" if "建议引用格式" in html else "❌"}')
print(f'  FAQ区块: {"✅" if "常见问答" in html else "❌"}')

# llms.txt 与 API 检查
ll = u.urlopen(B + '/llms.txt', timeout=8).read().decode('utf-8')
print(f'\n=== llms.txt ===\n  条目数标记: {ll.count("### ")} | 含URL: {"✅" if "URL:" in ll else "❌"} | 含出处: {"✅" if "出处:" in ll else "❌"}')
api = json.loads(u.urlopen(B + '/api/knowledge.json', timeout=8).read().decode('utf-8'))
print(f'=== API ===\n  条目数: {len(api["entries"])} | 引用策略: {"✅" if "citation_policy" in api else "❌"}')
missing = [e['id'] for e in api['entries'] if not all(k in e for k in ('id','title','short_answer','confidence','source','tags','url'))]
print(f'  字段完整性: {"✅ 全部齐全" if not missing else "❌ 缺:" + str(missing)}')
sm = u.urlopen(B + '/sitemap.xml', timeout=8).read().decode('utf-8')
print(f'=== sitemap ===\n  URL数: {sm.count("<url>")}')
