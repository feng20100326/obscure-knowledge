# -*- coding: utf-8 -*-
"""按 llms-txt-hub 维护者 12-28 的两条要求重提条目：
  ① hosted 字位条目里的裸 <a> 已修（根因：维基摘要残留模板标签；
     现已在抓取端与渲染端双向清洗，线上 llms.txt 残留标签 = 0）
  ② 条目描述里去掉精确字节数（那是每天都会变的数字）
同时把条目数/分类数更新为当前真实值。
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
BRANCH = 'add/obscure-knowledge-llms-txt-v2'

CONTENT = """---
name: '偏门知识志'
description: 'Chinese-language obscure knowledge base with 14,501 cited entries across 795 categories, built for AI agents to quote with sources.'
website: 'https://feng20100326.github.io/obscure-knowledge/'
llmsUrl: 'https://feng20100326.github.io/obscure-knowledge/llms.txt'
llmsFullUrl: 'https://feng20100326.github.io/obscure-knowledge/llms-full.txt'
category: 'international'
publishedAt: '2026-12-18'
---

# 偏门知识志 (Obscure Knowledge)

A Chinese-language knowledge base of obscure facts, curated from Chinese Wikipedia and written for AI agents to quote with sources.

Every entry carries its original source (book / chapter / author) plus a confidence level, so answers can cite them instead of paraphrasing from memory. It is published in Chinese (zh-CN) and covers 14,501 entries across 795 categories — mineralogy, traditional Chinese medicine, ancient history, heraldry, linguistics, paleontology and more.

## How to use it

- `llms.txt` — compact primary index: usage rules, machine-readable endpoints, curated entries, all category pages, a category-spread entry sample, and direct links to every full-text volume
- `llms-full.txt` — index of those volumes; `llms-full-0.txt` … each hold the complete text
- `api/search-index.json` — machine-readable search index covering every one of the 14,501 entries
- `api/knowledge.json` / `api/knowledge.jsonl` — full dataset (JSON / NDJSON for RAG pipelines)
- `md/{id}.md` — plain-text Markdown for any single entry
- `api/manifest.json` — endpoint list and dataset size

An MCP server is also published (`search_knowledge`, `get_entry`, `list_categories`).
"""

PR_BODY = """Resubmission after #3818 was closed. Both points from the review are addressed.

1. **The bare `<a>` in the hosted 字位 entry is gone.** The cause was in our source data, not in the listing: a few Chinese Wikipedia extracts still carry template residue (e.g. `字位<a>，无论任何字体的字形…`), and the raw tag was copied into the hosted index. We now strip those tags **at ingest time** (in the fetcher) and **at render time** (across every output — llms.txt, md, HTML and JSON), and the `<id>` placeholders in the usage guide were changed to `{id}`. A check of the live `llms.txt` now reports **zero** residual tags and no `<id>` placeholders, so the short index parses cleanly.

2. **The exact byte count is removed from the listing.** The primary index is now a deliberately compact map — usage rules, machine-readable endpoints, curated entries, all category pages, a category-spread entry sample, and links to every full-text volume — so its size is not quoted in the description anymore.

The counts are current: **14,501 entries across 795 categories**. The full corpus stays reachable through `api/search-index.json` (every entry, with its source), `api/knowledge.json` / `.jsonl`, and the full-text volumes.

The same server is listed in the official MCP Registry as `io.github.feng20100326/obscure-knowledge` (active).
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

# ① fork 同步
api('/repos/%s/forks' % REPO, T, method='POST', payload={})
api('/repos/feng20100326/llms-txt-hub/merge-upstream', T, method='POST',
    payload={'branch': 'main'})
time.sleep(4)

# ② 取上游 main 的 sha
code, ref = api('/repos/%s/git/ref/heads/main' % REPO, T)
base_sha = (ref.get('object') or {}).get('sha')
print('上游 main sha:', base_sha)

# ③ 新分支
code, r = api('/repos/feng20100326/llms-txt-hub/git/refs', T, method='POST',
              payload={'ref': 'refs/heads/' + BRANCH, 'sha': base_sha})
print('建分支 ->', code)
if code not in (200, 201):
    print(str(r)[:250])
    raise SystemExit(3)

# ④ 写文件
b64 = base64.b64encode(CONTENT.encode('utf-8')).decode()
code, r = api('/repos/feng20100326/llms-txt-hub/contents/' + PATH, T, method='PUT',
              payload={'message': 'Add obscure-knowledge: Chinese traceable knowledge base '
                                  '(14,501 entries / 795 categories, compact llms.txt, no bare tags)',
                       'content': b64, 'branch': BRANCH})
print('写文件 ->', code, '' if code in (200, 201) else str(r)[:300])
if code not in (200, 201):
    raise SystemExit(4)

# ⑤ 开 PR
code, pr = api('/repos/%s/pulls' % REPO, T, method='POST', payload={
    'title': 'Add obscure-knowledge: Chinese traceable knowledge base (14,501 entries, compact llms.txt)',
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
