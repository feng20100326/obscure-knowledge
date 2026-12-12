import urllib.request as u
import ssl

CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
op = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}

cands = [
    'https://passport.baidu.com/v2/?regtype=email',
    'https://passport.baidu.com/v2/?regtype=phone',
    'https://passport.baidu.com/reg?regtype=email',
    'https://passport.baidu.com/newreg?regtype=email',
    'https://passport.baidu.com/v2/?login&regtype=email',
    'https://passport.baidu.com/static/captcha/tuxing.html',
]
for url in cands:
    try:
        r = op.open(u.Request(url, headers=UA), timeout=20)
        body = r.read().decode('utf-8', 'ignore')
        import re
        m = re.search(r'<title>(.*?)</title>', body)
        forms = re.findall(r'name="([^"]+)"', body)[:12]
        print(f'{r.status} {url}\n    title={m.group(1) if m else "?"}  inputs={forms}')
    except Exception as e:
        print(f'ERR {url}  {type(e).__name__}')

# 从登录页里找注册链接的真实 href
try:
    r = op.open(u.Request('https://passport.baidu.com/v2/?login', headers=UA), timeout=20)
    h = r.read().decode('utf-8', 'ignore')
    import re
    idx = h.find('立即注册')
    print('\n--- 登录页"立即注册"附近源码 ---')
    print(h[max(0, idx - 400):idx + 120].replace('\n', ' ')[-520:])
except Exception as e:
    print('ERR login page', e)
