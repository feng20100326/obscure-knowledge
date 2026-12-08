import sys
import traceback
sys.path.insert(0, r'C:\Users\35282\.dsh\bot\workspace\knowledge-site\tools')
import iterate

# 复现数据一致性检查
import json
import urllib.request as u
try:
    raw = iterate.OPENER.open(u.Request(iterate.SITE + '/api/knowledge.json',
           headers={'User-Agent': 'M'}, timeout=15)).read().decode()
    print('api ok', len(raw))
    api = json.loads(raw)
    print('entries', len(api.get('entries', [])))
    raw2 = iterate.OPENER.open(u.Request(iterate.SITE + '/sitemap.xml',
           headers={'User-Agent': 'M'}, timeout=15)).read().decode()
    print('sitemap ok', raw2.count('<url>'))
except Exception:
    traceback.print_exc()
