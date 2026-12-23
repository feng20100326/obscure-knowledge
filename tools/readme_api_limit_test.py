# -*- coding: utf-8 -*-
"""验证假设：README 超过 GitHub contents API 的 1MB 上限时，content 字段为空。

若 Glama 用 contents API 读 README，我们的 1.5MB README 会返回空内容 →
解析不到 mcpServers → 收录不了。

对比：已收录样本（README 几 KB）vs 我们（1.5MB）。
"""
import base64
import json
import ssl
import subprocess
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


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok):
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=90)
            return json.loads(r.read().decode())
        except Exception:
            pass
    return {}


def main():
    tok = gh_token()
    print('########## A. contents API 对不同大小 README 的返回 ##########')
    for repo in ('feng20100326/obscure-knowledge', '06ketan/slideshot',
                 'ChenLiangChong/knowledgeGraph', 'LaserFocused-ee/ai-docs-mcp'):
        d = api('/repos/%s/contents/README.md' % repo, tok)
        if not isinstance(d, dict) or 'size' not in d:
            print('  %-40s -> 取不到' % repo)
            continue
        size = d['size']
        content = d.get('content') or ''
        encoding = d.get('encoding')
        print('  %-40s size=%d (%.2f MB) content长度=%d encoding=%s' % (
            repo, size, size / 1024 / 1024, len(content), encoding))
        if content:
            try:
                txt = base64.b64decode(content).decode('utf-8', 'ignore')
                has = 'mcpServers' in txt
                print('       解码后 %d 字符，含 mcpServers=%s' % (len(txt), has))
            except Exception as e:
                print('       解码失败', e)

    print()
    print('########## B. GitHub API 大文件限制的官方说明 ##########')
    d = api('/repos/feng20100326/obscure-knowledge/contents/README.md', tok)
    if isinstance(d, dict):
        print('  encoding =', repr(d.get('encoding')), '（"none" 表示超限未返回内容）')
        print('  download_url =', (d.get('download_url') or '')[:90])

    print()
    print('########## C. 我们的 README 各段落体积 ##########')
    d = api('/repos/feng20100326/obscure-knowledge/contents/README.md', tok)
    size = d.get('size', 0)
    print('  总大小: %d bytes (%.2f MB)，1MB 上限: %s' % (
        size, size / 1024 / 1024, '超过 ✗' if size > 1024 * 1024 else '未超 ✓'))
    print('  → 若超过，contents API 的 content 为空，目录站（Glama）就读不到任何安装信息')


if __name__ == '__main__':
    main()
