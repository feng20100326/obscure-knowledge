# -*- coding: utf-8 -*-
"""校验 MCPB Release 资产可访问性（模拟 Registry 的 HEAD 校验）+ 写入 server.json packages。"""
import hashlib
import json
import os
import ssl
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
URL = 'https://github.com/feng20100326/obscure-knowledge/releases/download/v1.2.0/obscure-knowledge-mcp.mcpb'


def head_like_registry():
    """复刻 internal/validators/registries/mcpb.go 的 HEAD 校验逻辑。"""
    for o in OPENERS:
        try:
            req = u.Request(URL, method='HEAD')
            req.add_header('User-Agent', 'MCP-Registry-Validator/1.0')
            r = o.open(req, timeout=20)
            print('HEAD status:', r.getcode(), '-> accepted (200)')
            return True
        except urllib.error.HTTPError as e:
            loc = e.headers.get('Location') if e.headers else None
            print('HEAD status:', e.code, 'Location:', (loc or '')[:90])
            if 300 <= e.code < 400 and loc:
                print('-> accepted (302 with Location)')
                return True
            print('-> REJECTED')
            return False
        except Exception as e:
            print('err', e)
    return False


def download_and_hash():
    for o in OPENERS:
        try:
            req = u.Request(URL)
            req.add_header('User-Agent', 'Mozilla/5.0')
            r = o.open(req, timeout=60)
            data = r.read()
            digest = hashlib.sha256(data).hexdigest()
            print('downloaded bytes:', len(data), 'sha256:', digest)
            return digest
        except Exception as e:
            print('dl err', e)
    return ''


def main():
    print('=== 1. Registry 式 HEAD 校验 ===')
    ok = head_like_registry()
    if not ok:
        print('ABORT: asset not publicly accessible')
        return

    print()
    print('=== 2. 线上资产 sha256（与本地比对） ===')
    remote_sha = download_and_hash()
    local_sha = open(os.path.join(ROOT, 'dist', '_mcpb_sha256.txt')).read().strip()
    print('local  sha256:', local_sha)
    print('remote sha256:', remote_sha)
    if remote_sha != local_sha:
        print('WARN: sha mismatch')
        return
    print('SHA MATCH -> use', remote_sha)

    print()
    print('=== 3. 写入 server.json packages ===')
    p = os.path.join(ROOT, 'mcp', 'server.json')
    j = json.load(open(p, encoding='utf-8'))
    j['packages'] = [{
        "registryType": "mcpb",
        "identifier": URL,
        "fileSha256": remote_sha,
        "transport": {"type": "stdio"}
    }]
    j['version'] = '1.2.0'
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(j, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(j, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
