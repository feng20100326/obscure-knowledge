# -*- coding: utf-8 -*-
import json, ssl, subprocess, time, urllib.error, urllib.request as u
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
OPENERS = [u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
           u.build_opener(u.ProxyHandler({'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}), u.HTTPSHandler(context=CTX))]
def gh_token():
    p = subprocess.run(['git','credential','fill'], input='protocol=https\nhost=github.com\n\n', capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='): return line.split('=',1)[1].strip()
    return ''
def api(path, tok, method='GET', data=None):
    body = json.dumps(data).encode() if data is not None else None
    h = {'Authorization':'Bearer '+tok,'User-Agent':'dsh','Accept':'application/vnd.github+json'}
    if data is not None: h['Content-Type']='application/json'
    for i in range(4):
        for op in OPENERS:
            try:
                r = op.open(u.Request('https://api.github.com'+path, data=body, headers=h, method=method), timeout=45)
                return json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                return {'HTTP':e.code,'body':e.read().decode('utf-8','ignore')[:300]}
            except Exception: pass
        time.sleep(2)
    return {'ERR':'network'}
tok = gh_token()
for repo, num in [('thedaviddias/llms-txt-hub',3429), ('YuzeHao2023/Awesome-MCP-Servers',1506)]:
    print('=== %s PR #%s ===' % (repo,num))
    pr = api('/repos/%s/pulls/%d'%(repo,num), tok)
    print('  state=%s merged=%s mergeable_state=%s draft=%s' % (pr.get('state'),pr.get('merged'),pr.get('mergeable_state'),pr.get('draft')))
    print('  ', pr.get('html_url'))
    for c in api('/repos/%s/commits/%s/check-runs'%(repo,pr.get('head',{}).get('sha','')), tok).get('check_runs',[]) or []:
        print('   CI:', c['name'], c['status'], c.get('conclusion'))
    cms = api('/repos/%s/issues/%d/comments'%(repo,num), tok)
    if isinstance(cms,list):
        for x in cms[-3:]:
            print('   comment[%s]: %s' % (x['user']['login'], x['body'].replace(chr(10),' ')[:200]))
    rv = api('/repos/%s/pulls/%d/reviews'%(repo,num), tok)
    if isinstance(rv,list):
        for x in rv[-3:]:
            print('   review[%s] %s: %s' % (x['user']['login'], x['state'], (x.get('body') or '').replace(chr(10),' ')[:200]))
