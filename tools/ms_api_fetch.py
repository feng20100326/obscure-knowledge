# -*- coding: utf-8 -*-
"""用 ModelScope 的 API 直接取模型列表（浏览器渲染今天不稳定，API 更可靠）。

写入 tools/_ms_snapshot.txt，供 ming_probe.py 比对基线。
"""
import io
import json
import os
import ssl
import urllib.parse
import urllib.request as u
import urllib.error

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'tools', '_ms_snapshot.txt')


def get(url):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': UA,
                                               'Accept': 'application/json'}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    cands = [
        ('https://modelscope.cn/api/v1/models?Name=Ming-Image&PageSize=60&PageNumber=1',
         'models list v1'),
        ('https://modelscope.cn/api/v1/dolphin/models?Name=Ming-Image',
         'dolphin models'),
        ('https://www.modelscope.cn/api/v1/models?Name=Ming-Image&PageSize=60',
         'www models'),
    ]
    for url, label in cands:
        c, b = get(url)
        print('=== %s ===' % label)
        print('  HTTP', c, 'len', len(b) if b else 0)
        if c == 200 and b:
            try:
                j = json.loads(b)
                data = j.get('Data') or j.get('data') or {}
                models = data.get('Model', {}).get('Models') if isinstance(data, dict) else None
                if models is None and isinstance(data, dict):
                    models = data.get('models')
                if models:
                    print('  命中 %d 个模型:' % len(models))
                    lines = ['共找到 %d 个结果' % len(models)]
                    for m in models:
                        name = m.get('Name') or m.get('Path') or '?'
                        lines.append(name)
                        dl = m.get('Downloads') or m.get('downloads')
                        if dl:
                            lines.append(str(dl))
                    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
                        f.write('\n'.join(lines) + '\n')
                    print('  已写入 tools/_ms_snapshot.txt')
                    print('  前 6 个:', [m.get('Name') or m.get('Path') for m in models[:6]])
                    return
                print('  结构:', json.dumps(j, ensure_ascii=False)[:300])
            except Exception as e:
                print('  parse err', e, b[:200])


if __name__ == '__main__':
    main()
