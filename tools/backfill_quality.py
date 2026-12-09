# -*- coding: utf-8 -*-
"""回填清洗：给已入库的批量条目补 confidence_level、按内容重判置信度、清维基维护模板标签、去标题冗余后缀
用法：python tools/backfill_quality.py
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fetch_wiki import clean_cats, classify_confidence  # noqa: E402

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
WF = ROOT / 'content' / 'wiki_entries.json'
KF = ROOT / 'content' / 'knowledge.json'

entries = json.loads(WF.read_text(encoding='utf-8'))
changed = 0
touched = 0

for e in entries:
    before = json.dumps(e, ensure_ascii=False, sort_keys=True)
    # 1) 置信度按正文重判（有区分度）
    text = ' '.join(e.get('body') or []) + ' ' + (e.get('short_answer') or '')
    conf, lvl = classify_confidence(text, e.get('wiki_title') or e.get('title', ''))
    e['confidence'] = conf
    e['confidence_level'] = lvl
    # 2) 标签清洗：去掉维基维护模板/项目性分类类标签
    raw_tags = list(e.get('tags') or [])
    cleaned = clean_cats([t for t in raw_tags if t not in ('维基百科',)])
    cat = e.get('cat')
    if cat:
        cleaned = clean_cats(cleaned + [cat])
    # 分类本身也可能是项目性分类（如「全部小作品」），一并清掉
    cleaned = clean_cats(cleaned)
    e['tags'] = list(dict.fromkeys(cleaned))
    # 3) 标题去冗余后缀「（分类）」
    t = e.get('title', '')
    if cat and t.endswith(f'（{cat}）'):
        e['title'] = t[: -len(f'（{cat}）')]
    # 4) source.book 用原始 wiki 标题（去掉后缀）
    wt = e.get('wiki_title')
    if wt:
        e['source']['book'] = f'中文维基百科条目「{wt}」'
    after = json.dumps(e, ensure_ascii=False, sort_keys=True)
    if before != after:
        changed += 1
    if e.get('confidence_level') != 'high':
        touched += 1

WF.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding='utf-8')

# 精编条目也补 confidence_level
kf = json.loads(KF.read_text(encoding='utf-8'))
for e in kf.get('entries', []):
    if 'confidence_level' not in e:
        c = e.get('confidence', '')
        e['confidence_level'] = 'low' if ('争议' in c or '估算' in c) else ('high' if ('原文可查' in c or '一手实测' in c) else 'medium')
KF.write_text(json.dumps(kf, ensure_ascii=False, indent=1), encoding='utf-8')

print(f'批量条目 {len(entries)} 条，修改 {changed} 条')
print(f'置信度分布：high={sum(1 for e in entries if e.get("confidence_level") == "high")} '
      f'medium={sum(1 for e in entries if e.get("confidence_level") == "medium")} '
      f'low={sum(1 for e in entries if e.get("confidence_level") == "low")}')
print('样例标题：', ' | '.join(e['title'] for e in entries[:5]))
print('样例标签：', entries[0].get('tags'))
print('样例置信度：', entries[0].get('confidence'))
