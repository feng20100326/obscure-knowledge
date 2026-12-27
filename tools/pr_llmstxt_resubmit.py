# -*- coding: utf-8 -*-
"""按 llms-txt-hub 维护者 12-26 的四项要求重提条目 PR：
  ① compact primary index under 1 MiB   → 线上 llms.txt = 969,698 字节
  ② links to the volumes               → llms.txt 内含 64 册链接
  ③ the international category          → category: 'international'
  ④ an updated description              → 12,657 条 / 659 分类
"""
import base64
import json
import ssl
import subprocess
import sys
import time
import urllib.request as u
import urllib.error

sys.stdout.reconfigure(encoding='utf-8')
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
           u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX))]
REPO = 'thedaviddias/llms-txt-hub'
PATH = 'packages/content/data/websites/obscure-knowledge-llms-txt.mdx'
BRANCH = 'add/obscure-knowledge-llms-txt'

CONTENT = """---
name: '偏门知识志'
description: 'Chinese-language obscure knowledge base with 12,657 cited entries across 659 categories, built for AI agents to quote with sources.'
website: 'https://feng20100326.github.io/obscure-knowledge/'
llmsUrl: 'https://feng20100326.github.io/obscure-knowledge/llms.txt'
llmsFullUrl: 'https://feng20100326.github.io/obscure-knowledge/llms-full.txt'
category: 'international'
publishedAt: '2026-12-18'
---

# 偏门知识志 (Obscure Knowledge)

A Chinese-language knowledge base of obscure facts, curated from Chinese Wikipedia and written for AI agents to quote with sources.

Every entry carries its original source (book / chapter / author) plus a confidence level, so answers can cite them instead of paraphrasing from memory. It is published in Chinese (zh-CN) and covers 12,657 entries across 659 categories — mineralogy, traditional Chinese medicine, ancient history, heraldry, linguistics, paleontology and more.

## How to use it

- `llms.txt` — compact primary index (969,698 bytes): categories, curated entries, a category-spread entry sample and direct links to all 64 full-text volumes
- `llms-full.txt` — index of those 64 volumes; `llms-full-0.txt` … `llms-full-63.txt` hold the complete text
- `api/search-index.json` — machine-readable search index covering every one of the 12,657 entries
- `api/knowledge.json` / `api/knowledge.jsonl` — full dataset (JSON / NDJSON for RAG pipelines)
- `md/<id>.md` — plain-text Markdown for any single entry
- `api/manifest.json` — endpoint list and dataset size

An MCP server is also published (`search_knowledge`, `get_entry`, `list_categories`).
"""

PR_BODY = """Resubmission after #3429 was closed. Addressing the four requirements from the review:

1. **Compact primary index under 1 MiB** — `llms.txt` is now **969,698 bytes** (Content-Length confirmed on the live URL; it was 6,164,201). It keeps the usage rules, the machine-readable endpoints, 30 curated entries, all 659 category links and a category-spread entry sample, and now fits comfortably under the limit.
2. **Links to the volumes** — the primary index carries a dedicated *llms-full volumes* section linking all **64 volumes** (`llms-full-0.txt` … `llms-full-63.txt`) with their entry ranges. `llms-full.txt` remains the volume index.
3. **The international category** — `category: 'international'` (the content is published in Chinese, zh-CN).
4. **Updated description** — the listing now states the real current size: **12,657 entries across 659 categories** (was 6,454 / 501).

The full corpus is still reachable: `api/search-index.json` indexes every entry with its source, `api/knowledge.json` / `.jsonl` carry the structured dataset, and the 64 volumes carry the complete text.
"""


def tok():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, t, method='GET', payload=None):
    h = {'Authorization': 'Bearer ' + t, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'}
    data = json.dumps(payload).encode() if payload is not None else None
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://api.github.com' + path, headers=h,
                                 data=data, method=method), timeout=120)
            body = r.read().decode('utf-8', 'ignore')
            try:
                return r.getcode(), json.loads(body)
            except Exception:
                return r.getcode(), body
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


T = tok()

# ① fork（202 Accepted 才是正常的异步创建）
code, f = api('/repos/%s/forks' % REPO, T, method='POST', payload={})
print('fork ->', code)
if code not in (200, 201, 202):
    code2, f2 = api('/repos/feng20100326/llms-txt-hub', T)
    print('fork 已存在? ->', code2)
    if code2 != 200:
        print('FORK_FAIL', str(f)[:300])
        raise SystemExit(2)
    # 已存在则从上游同步 main
    api('/repos/feng20100326/llms-txt-hub/merge-upstream', T, method='POST',
        payload={'branch': 'main'})
    time.sleep(3)

# ② 取上游 main 的 sha，作为新分支基点
code, ref = api('/repos/%s/git/ref/heads/main' % REPO, T)
base_sha = (ref.get('object') or {}).get('sha') if isinstance(ref, dict) else None
print('上游 main sha:', base_sha)

# ③ 建分支
code, r = api('/repos/feng20100326/llms-txt-hub/git/refs', T, method='POST',
              payload={'ref': 'refs/heads/' + BRANCH, 'sha': base_sha})
print('建分支 ->', code, '' if code in (200, 201) else str(r)[:200])
if code not in (200, 201):
    raise SystemExit(3)

# ④ 写文件
b64 = base64.b64encode(CONTENT.encode('utf-8')).decode()
code, r = api('/repos/feng20100326/llms-txt-hub/contents/' + PATH, T, method='PUT',
              payload={'message': 'Add obscure-knowledge: Chinese traceable knowledge base '
                                  '(12,657 entries / 659 categories, compact llms.txt < 1 MiB)',
                       'content': b64, 'branch': BRANCH})
print('写文件 ->', code, '' if code in (200, 201) else str(r)[:400])
if code not in (200, 201):
    raise SystemExit(4)

# ⑤ 开 PR
code, pr = api('/repos/%s/pulls' % REPO, T, method='POST', payload={
    'title': 'Add obscure-knowledge: Chinese traceable knowledge base (12,657 entries, compact llms.txt)',
    'body': PR_BODY,
    'head': 'feng20100326:' + BRANCH,
    'base': 'main',
})
print('PR ->', code)
if code in (200, 201):
    print('  编号 #%s' % pr.get('number'))
    print('  链接 %s' % pr.get('html_url'))
    print('  +%s/-%s' % (pr.get('additions'), pr.get('deletions')))
else:
    print(str(pr)[:500])
