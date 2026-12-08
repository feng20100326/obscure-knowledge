# -*- coding: utf-8 -*-
"""批量抽取冷门条目（中文维基百科）
策略：遍历冷门领域种子分类 → 拉分类成员 → 逐条取摘要/分类/链接 → 过滤 → 写入 wiki_entries.json
每条保留：标题、结论前置摘要、正文、分类标签、原始URL、许可(CC BY-SA 4.0)
只收冷门（剔除列表页/消歧义/过短/过长/热门词），保证站点调性。
"""
import urllib.request as u
import urllib.parse as up
import json
import ssl
import time
import random
from pathlib import Path
from datetime import datetime

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
OUT = ROOT / 'content' / 'wiki_entries.json'
STATE = ROOT / '_seen_ids.json'

CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
OPENER = u.build_opener(u.HTTPSHandler(context=CTX))
UA = {'User-Agent': 'BiasKnowledgeBot/1.0 (educational knowledge site; contact 2194421821@qq.com)'}
API = 'https://zh.wikipedia.org/w/api.php'

# 冷门领域种子分类（存在性会自动校验）
SEED_CATS = [
    'Category:人名试剂', 'Category:有机锂化合物', 'Category:有机化学试剂',
    'Category:矿物', 'Category:岩石', 'Category:化学试剂',
    'Category:植物', 'Category:昆虫', 'Category:动物', 'Category:真菌',
    'Category:中国古代人物', 'Category:历史人物', 'Category:作曲家',
    'Category:中国古代地名', 'Category:方言', 'Category:语言学',
    'Category:天文学', 'Category:数学', 'Category:地质学',
    'Category:本草', 'Category:中医药', 'Category:中医',
    'Category:兵器', 'Category:乐器', 'Category:服饰', 'Category:食品',
    'Category:饮料', 'Category:建筑', 'Category:疾病', 'Category:药物',
    'Category:红楼梦', 'Category:西游记', 'Category:三国演义', 'Category:水浒传',
    'Category:明朝', 'Category:宋朝', 'Category:唐朝', 'Category:先秦',
    'Category:昆虫学', 'Category:生物学', 'Category:生态学',
    'Category:古代经济', 'Category:货币史', 'Category:经济史',
    'Category:西汉', 'Category:东汉', 'Category:西晋', 'Category:东晋',
    'Category:南北朝', 'Category:隋朝', 'Category:五代十国', 'Category:辽朝',
    'Category:金朝', 'Category:元朝', 'Category:清朝',
    'Category:中国古代科技', 'Category:中国古代医学', 'Category:天文学史',
    'Category:矿物学', 'Category:植物学', 'Category:动物学', 'Category:昆虫学',
    'Category:真菌学', 'Category:藻类', 'Category:苔藓', 'Category:蕨类',
    'Category:古代兵器', 'Category:冷兵器', 'Category:盔甲', 'Category:古代乐器',
    'Category:中国古代服饰', 'Category:古代饮食', 'Category:酒文化',
    'Category:古代建筑', 'Category:园林', 'Category:墓葬', 'Category:碑刻',
    'Category:方言学', 'Category:音韵学', 'Category:训诂学', 'Category:文字学',
    'Category:古籍', 'Category:地方志', 'Category:族谱', 'Category:谚语',
    'Category:中药', 'Category:方剂', 'Category:针灸', 'Category:经络',
    'Category:名贵药材', 'Category:香料', 'Category:颜料', 'Category:染料',
    'Category:数列', 'Category:数论', 'Category:几何学', 'Category:概率论',
    'Category:古生物', 'Category:古生物学家', 'Category:化石',
    'Category:候鸟', 'Category:留鸟', 'Category:候鸟迁徙', 'Category:观鸟',
]

# 明显热门/无价值类目（剔除）
BAD_CATS = ('消歧义', '列表', '模板', '维基百科', '年份', 'Films', '电视剧', '电影',
            '游戏', '动漫', '流行', '体育', '足球', '篮球', '明星', '歌手')
# 标题黑名单
BAD_TITLE = ('列表', '消歧义', '模板', '帮助', '分类:', 'Portal:', 'Wiktionary')


def api(params, tries=3):
    url = API + '?' + up.urlencode(params)
    for i in range(tries):
        try:
            req = u.Request(url, headers=UA)
            return json.loads(OPENER.open(req, timeout=25).read().decode())
        except Exception as e:
            if i == tries - 1:
                print('   API失败:', type(e).__name__, str(e)[:60])
                return {}
            time.sleep(2)
    return {}


def cat_members(cat, limit=50, pages=4):
    """翻页拉全分类成员"""
    out, cont = [], None
    for _ in range(pages):
        p = {'action': 'query', 'format': 'json', 'list': 'categorymembers',
             'cmtitle': cat, 'cmlimit': str(limit), 'cmnamespace': '0',
             'cmtype': 'page', 'formatversion': '2'}
        if cont:
            p['cmcontinue'] = cont
        d = api(p)
        got = d.get('query', {}).get('categorymembers', [])
        out += [m['title'] for m in got]
        cont = d.get('continue', {}).get('cmcontinue')
        if not cont or not got:
            break
        time.sleep(0.25)
    return out


def page_detail(titles):
    """批量取 40 条的摘要+分类+URL"""
    if not titles:
        return []
    d = api({'action': 'query', 'format': 'json', 'titles': '|'.join(titles),
             'prop': 'extracts|info|categories', 'exintro': '1', 'explaintext': '1',
             'inprop': 'url', 'cllimit': 'max', 'formatversion': '2'})
    out = []
    for p in d.get('query', {}).get('pages', []):
        if p.get('missing'):
            continue
        out.append(p)
    return out


def build_entry(p, cat):
    title = p.get('title', '')
    extract = (p.get('extract') or '').strip()
    url = (p.get('fullurl') or '').strip()
    cats = [c['title'].replace('Category:', '') for c in (p.get('categories') or [])]
    # 过滤
    if not title or not extract or not url:
        return None
    if len(extract) < 200 or len(extract) > 4000:
        return None
    if any(b in title for b in BAD_TITLE):
        return None
    if not cats:
        return None
    # 热门判定：分类多且命中黑名单才丢弃（冷门条目分类少）
    bad_hit = sum(1 for c in cats if any(b in c for b in BAD_CATS))
    if bad_hit >= 2 or (len(cats) >= 6 and bad_hit >= 1):
        return None
    paras = [x.strip() for x in extract.split('\n') if x.strip()]
    if len(paras) < 2:
        return None
    short = paras[0][:220]
    body = paras[:6]
    # FAQ：从摘要自动生成两个问答（可溯源、可直接被AI抽取）
    faq = [
        {"q": f"{title}是什么？",
         "a": short + f"（本条依据中文维基百科「{title}」条目整理，原文链接见出处。）"},
    ]
    if len(paras) > 1:
        faq.append({"q": f"{title}有哪些需要进一步核对的细节？",
                    "a": f"本条目摘要涵盖：{paras[1][:180]} 具体数值、年代与专有名词请回原条目核对，"
                         f"原始链接：{url}"})
    cid = 'wiki-' + str(abs(hash(title)) % 10**10)
    return {
        "id": cid,
        "title": f"{title}（{cat}）",
        "short_answer": short,
        "confidence": "维基百科条目整理（可溯源；专有数值请回原条目核对）",
        "source": {
            "book": f"中文维基百科条目「{title}」",
            "chapter": cat,
            "author": "维基百科中文社区贡献者",
            "note": f"本条为结构化整理，原文采用 CC BY-SA 4.0 许可，署名要求已保留。原文链接：{url}",
        },
        "tags": cats[:6] + ["维基百科", cat],
        "body": body,
        "faq": faq,
        "wiki_url": url,
        "wiki_title": title,
        "cat": cat,
    }


def main(target=300):
    seen = set(json.loads(STATE.read_text(encoding='utf-8'))) if STATE.exists() else set()
    print(f'已收录 {len(seen)} 条，本次目标新增 {target} 条')
    new = []
    tried = 0
    random.seed(int(time.time()))
    cats = list(SEED_CATS)
    random.shuffle(cats)
    for cat in cats:
        if len(new) >= target:
            break
        members = cat_members(cat, 50)
        if not members:
            continue
        # 打散以避免全是同批
        random.shuffle(members)
        for i in range(0, len(members), 40):
            if len(new) >= target:
                break
            batch = [t for t in members[i:i + 40] if t not in seen]
            tried += len(batch)
            for p in page_detail(batch):
                e = build_entry(p, cat.replace('Category:', ''))
                if e and e['id'] not in seen:
                    seen.add(e['id'])
                    new.append(e)
            time.sleep(0.4)
        print(f'  {cat}: 累计 {len(new)}')
    # 写文件
    old = []
    if OUT.exists():
        old = json.loads(OUT.read_text(encoding='utf-8'))
    allv = old + new
    OUT.write_text(json.dumps(allv, ensure_ascii=False, indent=1), encoding='utf-8')
    STATE.write_text(json.dumps(sorted(seen), ensure_ascii=False), encoding='utf-8')
    print(f'\n完成：新增 {len(new)} 条（尝试 {tried} 个候选），wiki 条目库累计 {len(allv)} 条')
    print(f'耗时 {time.time() - 0:.0f}s')


if __name__ == '__main__':
    import sys
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    main(n)
