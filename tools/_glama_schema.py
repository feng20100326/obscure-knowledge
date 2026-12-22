# -*- coding: utf-8 -*-
import json, ssl, urllib.request as u, urllib.error
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
PROXY={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
OPENERS=[u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
         u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX))]
def get(url):
    for o in OPENERS:
        try:
            r=o.open(u.Request(url, headers={'User-Agent':'dsh','Accept':'application/json,text/plain,*/*'}), timeout=60)
            return r.getcode(), r.read().decode('utf-8','ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8','ignore')
        except Exception as e: err=str(e)
    return None, err
c,b = get('https://glama.ai/mcp/schemas/server.json')
print('schema ->', c, 'len', len(b) if b else 0)
if b:
    try:
        j=json.loads(b)
        print(json.dumps(j, ensure_ascii=False, indent=2)[:2500])
    except Exception:
        print(b[:1500])
