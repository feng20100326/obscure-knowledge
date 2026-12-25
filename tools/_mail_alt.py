# -*- coding: utf-8 -*-
import ssl, urllib.request as u, urllib.error, json, time
CTX=ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
PROXY={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
OPS=[u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
     u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX))]
def get(url,hdr=None):
    h={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36','Accept':'application/json,text/javascript,*/*'}
    if hdr: h.update(hdr)
    for o in OPS:
        try:
            r=o.open(u.Request(url,headers=h),timeout=45)
            return r.getcode(), r.read().decode('utf-8','ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8','ignore')[:150]
        except Exception: pass
    return None,''
print('--- 1. guerrillamail 已知地址（上次成功过的 sid）---')
for f in ['get_email_address','check_email&seq=0&sid_token=cni34s4rlvbn8rv4idpvk6vq8v']:
    c,b = get('https://api.guerrillamail.com/ajax.php?f='+f, {'Referer':'https://www.guerrillamail.com/'})
    print('  %-28s -> %s %s' % (f[:28], c, (b or '')[:150].replace('\n',' ')))
print('--- 2. 备选服务 ---')
for name,url in [('mail.gw','https://api.mail.gw/domains'),
                 ('1seemail','https://www.1seemail.com/api/v1/?action=genRandomMailbox&count=1'),
                 ('dropmail','https://dropmail.me/api/graphql/web-test-12345'),
                 ('etempmail','https://etempmail.com/')]:
    c,b = get(url)
    print('  %-12s -> %s %s' % (name, c, (b or '')[:140].replace('\n',' ')))
