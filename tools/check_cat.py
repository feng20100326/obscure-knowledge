import urllib.request as u
import urllib.parse as up
import ssl
import os

SITE = 'https://feng20100326.github.io/obscure-knowledge'
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
op = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=ctx))
D = r'C:\Users\35282\.dsh\bot\workspace\knowledge-site\static\by-cat'

names = os.listdir(D)
print(f'本地分类页 {len(names)} 个')
ok = 0
for n in names[:6]:
    url = SITE + '/by-cat/' + up.quote(n)
    try:
        r = op.open(u.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20)
        print(f'  ✅ {n}  {r.status} {len(r.read())}B')
        ok += 1
    except Exception as e:
        print(f'  ❌ {n}  {type(e).__name__}')
print(f'抽样 {ok}/{min(6,len(names))} 可达')
