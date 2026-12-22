# -*- coding: utf-8 -*-
"""写入 server.json 的 packages 字段（按当前版本 tag），带 Registry 式 HEAD 校验。"""
import hashlib
import io
import json
import os
import ssl
import sys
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
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def head_and_hash(url):
    for o in OPENERS:
        try:
            req = u.Request(url, method='HEAD')
            req.add_header('User-Agent', 'MCP-Registry-Validator/1.0')
            r = o.open(req, timeout=25)
            head_status = r.getcode()
            break
        except urllib.error.HTTPError as e:
            head_status = e.code
            loc = e.headers.get('Location') if e.headers else None
            if 300 <= e.code < 400 and loc:
                head_status = '302+Location'
            break
        except Exception:
            head_status = None
    else:
        return None, ''
    digest = ''
    for o in OPENERS:
        try:
            req = u.Request(url)
            req.add_header('User-Agent', 'Mozilla/5.0')
            r = o.open(req, timeout=90)
            data = r.read()
            digest = hashlib.sha256(data).hexdigest()
            break
        except Exception:
            pass
    return head_status, digest


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else 'v1.3.0'
    url = ('https://github.com/feng20100326/obscure-knowledge/releases/download/%s/'
           'obscure-knowledge-mcp.mcpb' % tag)
    print('HEAD 校验:', url)
    status, digest = head_and_hash(url)
    print('  head status:', status, '| sha256:', digest)
    if not digest:
        print('下载失败，中止')
        return

    local = io.open(os.path.join(ROOT, 'dist', '_mcpb_sha256.txt'), encoding='utf-8').read().strip()
    print('  local sha256:', local)
    if local != digest:
        print('  !! SHA 不一致，中止')
        return
    print('  SHA 一致 ✓')

    p = os.path.join(ROOT, 'mcp', 'server.json')
    j = json.load(io.open(p, encoding='utf-8'))
    j['packages'] = [{
        'registryType': 'mcpb',
        'identifier': url,
        'fileSha256': digest,
        'transport': {'type': 'stdio'},
    }]
    with io.open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(j, ensure_ascii=False, indent=2) + '\n')
    print('server.json packages 已更新 ->', j['version'])
    print(json.dumps(j['packages'], ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
