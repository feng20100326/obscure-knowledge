# -*- coding: utf-8 -*-
"""去重修复：
1) 旧 id 用的是 Python hash()（每进程随机），导致同一条目每次生成新 id，去重失效 → 库内出现同名重复条目
2) 本脚本按 wiki 标题合并重复条目，并把 id 统一改为稳定 md5 前10位
用法：python tools/dedupe_fix.py
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
WF = ROOT / 'content' / 'wiki_entries.json'
KF = ROOT / 'content' / 'knowledge.json'
STATE = ROOT / '_seen_ids.json'


def stable_id(title):
    return hashlib.md5(title.strip().encode('utf-8')).hexdigest()[:10]


def main():
    entries = json.loads(WF.read_text(encoding='utf-8'))
    print(f'修复前：{len(entries)} 条')

    by_key = {}
    order = []
    for e in entries:
        # 去重键：优先原始 wiki 标题，其次标题
        key = (e.get('wiki_title') or e.get('title') or '').strip()
        if not key:
            key = e.get('id', '')
        if key not in by_key:
            by_key[key] = e
            order.append(key)
        else:
            # 重复：保留信息更全的一条（正文更长 / 带 wiki_url）
            old = by_key[key]
            if len(' '.join(e.get('body') or [])) > len(' '.join(old.get('body') or [])):
                by_key[key] = e
    deduped = [by_key[k] for k in order]
    removed = len(entries) - len(deduped)
    print(f'合并重复：{removed} 条（保留 {len(deduped)} 条）')

    # id 统一改为稳定 md5，并记录旧 id 映射
    idmap = {}
    for e in deduped:
        title = (e.get('wiki_title') or e.get('title') or '').strip()
        new_id = 'wiki-' + stable_id(title)
        if e.get('id') != new_id:
            idmap[e['id']] = new_id
        e['id'] = new_id
    print(f'id 重映射：{len(idmap)} 条')
    if idmap:
        (ROOT / 'tools' / '_id_map.json').write_text(json.dumps(idmap, ensure_ascii=False, indent=1), encoding='utf-8')

    WF.write_text(json.dumps(deduped, ensure_ascii=False, indent=1), encoding='utf-8')

    # seen 状态改为存标题（比 id 更可靠）
    titles = sorted({(e.get('wiki_title') or e.get('title') or '').strip() for e in deduped})
    STATE.write_text(json.dumps(titles, ensure_ascii=False), encoding='utf-8')
    print(f'seen 状态已改为标题制：{len(titles)} 条')

    # 精编条目也统一检查
    kf = json.loads(KF.read_text(encoding='utf-8'))
    for e in kf.get('entries', []):
        e.setdefault('confidence_level', 'high' if '原文可查' in e.get('confidence', '') else 'medium')
    KF.write_text(json.dumps(kf, ensure_ascii=False, indent=1), encoding='utf-8')

    # 报告重复情况
    titles_seen = {}
    for e in deduped:
        t = (e.get('wiki_title') or e.get('title') or '').strip()
        titles_seen[t] = titles_seen.get(t, 0) + 1
    dup = {k: v for k, v in titles_seen.items() if v > 1}
    print(f'剩余重名：{len(dup)}')
    for k, v in list(dup.items())[:5]:
        print(f'  {k} x{v}')
    print(f'样例标题：', ' | '.join(e['title'] for e in deduped[:6]))


if __name__ == '__main__':
    sys.exit(main())
