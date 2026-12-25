# -*- coding: utf-8 -*-
import ssl, urllib.request as u, urllib.error, json, urllib.parse
CTX=ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
PROXY={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
OPS=[u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
     u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX))]
def get(url):
    for o in OPS:
        try:
            r=o.open(u.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json,*/*','Referer':'https://www.guerrillamail.com/'}),timeout=45)
            return r.getcode(), r.read().decode('utf-8','ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8','ignore')[:150]
        except Exception: pass
    return None,''
c,b = get('https://api.guerrillamail.com/ajax.php?f=get_email_address&lang=en')
print('get_email_address ->', c, (b or '')[:200])
try:
    d=json.loads(b)
    sid=d['sid_token']; print('email', d['email_addr'])
    c2,b2 = get('https://api.guerrillamail.com/ajax.php?f=check_email&seq=0&sid_token='+sid)
    print('check_email ->', c2)
    j=json.loads(b2)
    for m in (j.get('list') or [])[:6]:
        print('  -', m.get('mail_from'), '|', (m.get('mail_subject') or '')[:60])
except Exception as e:
    print('err', e)
