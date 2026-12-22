# -*- coding: utf-8 -*-
import ssl, urllib.request as u, urllib.error
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
PROXY={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
OPENERS=[u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
         u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX))]
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
def get(url):
    for o in OPENERS:
        try:
            r=o.open(u.Request(url, headers={'User-Agent':UA,'Accept':'text/html,*/*'}), timeout=60)
            return r.getcode(), r.read().decode('utf-8','ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8','ignore')
        except Exception as e:
            err=str(e)
    return None, err
for url in ['https://www.npmjs.com/signup',
            'https://www.npmjs.com/login',
            'https://www.npmjs.com/package/obscure-knowledge-mcp']:
    c,b = get(url)
    low=(b or '').lower()
    dd = 'datadome' in low or 'captcha' in low or 'are you a robot' in low
    print('%-56s -> %s len=%s datadome=%s' % (url, c, len(b) if b else 0, dd))
    if c==200 and b and 'signup' in url:
        print('   title/has form:', '/login' in b, '| signup form:', 'create an account' in low or 'password' in low)
