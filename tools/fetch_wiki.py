# -*- coding: utf-8 -*-
"""批量抽取冷门条目（中文维基百科）
策略：遍历冷门领域种子分类 → 拉分类成员 → 逐条取摘要/分类/链接 → 过滤 → 写入 wiki_entries.json
每条保留：标题、结论前置摘要、正文、分类标签、原始URL、许可(CC BY-SA 4.0)
只收冷门（剔除列表页/消歧义/过短/过长/热门词），保证站点调性。
"""
import urllib.request as u
import urllib.parse as up
import json
import re
import ssl
import time
import random
from pathlib import Path
from datetime import datetime

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
OUT = ROOT / 'content' / 'wiki_entries.json'
STATE = ROOT / '_seen_ids.json'

CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
# 抓取链路策略（12-12 实测 + 12-15 修正）：
# - 12-12：直连维基 25/25 成功，走代理 127.0.0.1:7897 只有 1/25 成功 → 当时判断"必须直连"。
# - 12-15：本机到 GitHub/维基的链路整条断了（Clash TUN fake-IP，直连 0/5 全失败），
#   但 7897 代理端口正常（0.6s 返回）。→ **策略升级为「直连优先，失败切代理」**：
#   链路好时直连更快更稳；链路断时代理能救回来。两全其美，不再二选一。
# - 环境变量里有 NO_PROXY/no_proxy、http_proxy/HTTP_PROXY 大小写双份，
#   urllib.getproxies() 遇到会异常 → 每个 opener 都显式指定，不依赖环境变量。
# - OpenerDirector 有连接池状态，多线程共享同一 opener 会 native crash
#   （退出码 4294967295，整条 shell 命令链被拖垮）→ 每线程独立 opener。
import threading

_TLS = threading.local()
PROXY_PORTS = ['127.0.0.1:7897', '127.0.0.1:7890']


def _build_openers():
    """[直连, 代理7897, 代理7890] —— 顺序即优先级"""
    ops = [u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))]
    for p in PROXY_PORTS:
        ops.append(u.build_opener(
            u.ProxyHandler({'http': f'http://{p}', 'https': f'http://{p}'}),
            u.HTTPSHandler(context=CTX)))
    return ops


def _opener():
    """当前线程专属 opener 组：显式指定，不受环境变量大小写冲突影响"""
    ops = getattr(_TLS, 'openers', None)
    if ops is None:
        ops = _build_openers()
        _TLS.openers = ops
    return ops


def _open_any(req, timeout=20):
    """依次尝试直连与各代理端口，返回第一个成功的 response。
    **链路自适应**：若当前首选链路连续失败（直连超时），自动把它降到优先级，
    下次直接走已验证可用的链路 —— 避免每个请求都先浪费 5-15 秒等直连超时。
    12-15 实测：链路断时直连要 25s 才失败，若每请求都试一遍，抓取会慢 10 倍。

    **【12-17 修正】按"速度"而非"第一个成功"选链路**：
    12-17 实测直连从 1.2s 劣化到 4s 且频繁失败 —— 直连"成功"但极慢，
    旧逻辑认为成功就不切代理，导致 392 分类 × 3 页要跑 26 分钟。
    现在记录每条链路的耗时，若当前首选明显慢（> 2.5s）就切到更快的链路。
    """
    last = None
    ops = _opener()
    pref = _PREF[0]
    order = list(range(len(ops)))
    if pref:
        order.remove(pref)
        order.insert(0, pref)
    for idx in order:
        t0 = time.monotonic()
        try:
            r = ops[idx].open(req, timeout=timeout)
            dt = time.monotonic() - t0
            # 记录耗时：当前首选慢 → 降级到直连优先，让下次探测重新选路
            if idx == pref and dt > 2.5:
                _PREF[0] = 0
            elif idx != pref:
                _PREF[0] = idx      # 记住更快/可用的链路
            return r
        except Exception as e:
            last = e
            if idx == pref:
                _PREF[0] = 0        # 首选失败，降回直连优先
    raise last if last else RuntimeError('no opener')


OPENER = _opener()          # 主线程用
_PREF = [0]                 # 当前首选链路下标（0=直连，1=代理7897，2=代理7890）
UA = {'User-Agent': 'BiasKnowledgeBot/1.0 (educational knowledge site; contact 2194421821@qq.com)'}
API = 'https://zh.wikipedia.org/w/api.php'

# 全局限流：避免多线程同时打 API 触发维基 400 / 握手超时。
_RATE_LOCK = threading.Lock()
_MIN_INTERVAL = 0.12        # 秒，两次请求最小间隔
_LAST = [0.0]


def _throttle():
    with _RATE_LOCK:
        now = time.monotonic()
        wait = _MIN_INTERVAL - (now - _LAST[0])
        if wait > 0:
            time.sleep(wait)
        _LAST[0] = time.monotonic()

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

# 自动扩池：按分类树向下发现子分类（维持日增的关键，手写列表会枯竭）
# 每个种子只下钻一层，取成员数适中的子分类
EXPAND_DEPTH = 2
EXPAND_MAX_TOTAL = 2000         # 单次扩池新增分类上限（12-28 从 400 放宽）
EXPAND_PARENTS_L2 = 500         # 二层下钻时，最多对多少个一层子分类再取子分类（控成本）
EXPAND_MIN_MEMBERS = 3
EXPAND_MAX_MEMBERS = 60
# 扩池时排除的方向（太热门或与内容无关）
EXPAND_SKIP = ('消歧义', '列表', '模板', '维基', '年份', '电影', '电视', '游戏',
               '动漫', '流行', '体育', '明星', '歌手', '条目', '使用', '含有',
               '格式', '链接', '页面', '分类:', '主题分类', 'Wikipedia:')

# 明显热门/无价值类目（剔除）
BAD_CATS = ('消歧义', '列表', '模板', '维基百科', '年份', 'Films', '电视剧', '电影',
            '游戏', '动漫', '流行', '体育', '足球', '篮球', '明星', '歌手')
# 标题黑名单
BAD_TITLE = ('列表', '消歧义', '模板', '帮助', '分类:', 'Portal:', 'Wiktionary')


def api(params, tries=6):
    """维基 API 调用（直连）。
    12-12 实测：直连 25/25 成功；偶发 SSL EOF/握手超时用重试吸收。
    HTTP 400/429/503 视为维基限流，退避更久。"""
    url = API + '?' + up.urlencode(params)
    last = ''
    for i in range(tries):
        try:
            _throttle()
            req = u.Request(url, headers=UA)
            # 超时收紧到 8s：12-17 实测直连劣化到 4s 时，15s 超时会让失败重试代价翻倍
            # （单次 api() 最坏 6×15+31=121s，3 页 = 363s，一个慢分类就能拖垮阶段）
            r = _open_any(req, timeout=8)
            time.sleep(0.06)
            return json.loads(r.read().decode())
        except u.HTTPError as e:
            last = f'HTTP {e.code}'
            if e.code in (400, 429, 503):
                time.sleep(min(30, 3 * (2 ** min(i, 3))))
            elif i < tries - 1:
                time.sleep(1.5 * (i + 1))
        except Exception as e:
            last = f'{type(e).__name__}: {str(e)[:60]}'
            if i < tries - 1:
                time.sleep(1.0 * (2 ** min(i, 3)))
    print('   API失败(重试%d次):'%tries, last, flush=True)
    return {}


def cat_members(cat, limit=50, pages=4, max_seconds=45):
    """翻页拉全分类成员。
    **单分类总时限（12-17）**：单个分类最坏 3 页 × 6 次重试 × 15s 超时 ≈ 360s，
    一个慢分类就能拖住整个阶段。超过 max_seconds 直接放弃该分类。"""
    out, cont = [], None
    t_start = time.time()
    for _ in range(pages):
        if time.time() - t_start > max_seconds:
            print(f'   分类 {cat} 超时({max_seconds}s)，放弃', flush=True)
            break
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


def subcategories(cat):
    """取某分类的直接子分类及其成员数"""
    d = api({'action': 'query', 'format': 'json', 'list': 'categorymembers',
             'cmtitle': cat, 'cmlimit': '500', 'cmtype': 'subcat',
             'formatversion': '2'})
    return [m['title'] for m in d.get('query', {}).get('categorymembers', [])]


def expand_cats(seeds):
    """按分类树自动扩展种子池——手写分类列表会枯竭，自动发现才能维持日增。
    结果缓存到 tools/_expanded_cats.json，24 小时内复用，避免每晚重复遍历。"""
    if EXPAND_DEPTH < 1:
        return seeds
    cache = ROOT / 'tools' / '_expanded_cats.json'
    if cache.exists():
        try:
            c = json.loads(cache.read_text(encoding='utf-8'))
            # 【12-28】缓存必须与当前扩池参数（深度/上限）绑定：
            # 参数变了就重新发现，否则改了 EXPAND_DEPTH 也仍在用旧的一层清单。
            if (time.time() - c.get('ts', 0) < 86400 and c.get('seeds') == len(seeds)
                    and c.get('depth') == EXPAND_DEPTH
                    and c.get('max_total') == EXPAND_MAX_TOTAL):
                extra = c.get('cats', [])
                print(f'  扩池（缓存）: 复用 {len(extra)} 个已采纳子分类', flush=True)
                return seeds + extra
        except Exception:
            pass
    found = []
    seen = set(seeds)
    for seed in seeds:
        if len(found) >= EXPAND_MAX_TOTAL:
            break
        try:
            subs = subcategories(seed)
        except Exception:
            continue
        for s in subs:
            if len(found) >= EXPAND_MAX_TOTAL:
                break
            if s in seen:
                continue
            if any(k in s for k in EXPAND_SKIP):
                continue
            seen.add(s)
            found.append(s)
        time.sleep(0.2)
    # 【12-28 新增·第二层下钻】只扩一层时，能发现的子分类就那么多（实测发现 400 → 采纳 297），
    # 这 297 个分类里的条目 12-28 已基本挖完（未收录只剩 976 条，pages=8 也只有 1,933 条）。
    # 而中文维基的分类树很深，**二层的子分类成员从未被采集过** —— 续航只能从这里来。
    # 成本控制：只对前 EXPAND_PARENTS_L2 个一层子分类再取一次子分类。
    if EXPAND_DEPTH >= 2:
        parents = list(found)
        n2 = 0
        for p in parents:
            if len(found) >= EXPAND_MAX_TOTAL or n2 >= EXPAND_PARENTS_L2:
                break
            n2 += 1
            try:
                subs2 = subcategories(p)
            except Exception:
                continue
            for s in subs2:
                if len(found) >= EXPAND_MAX_TOTAL:
                    break
                if s in seen:
                    continue
                if any(k in s for k in EXPAND_SKIP):
                    continue
                seen.add(s)
                found.append(s)
            time.sleep(0.1)
        print(f'  二层下钻：{n2} 个一层子分类 → 候选池累计 {len(found)}', flush=True)
    # 过滤掉成员数不合的（太冷=没内容，太热=不冷门）——并发请求，避免上百次串行等待
    good = []
    if found:
        from concurrent.futures import ThreadPoolExecutor
        def count_members(s):
            try:
                return s, len(cat_members(s, limit=60, pages=1))
            except Exception:
                return s, -1
        with ThreadPoolExecutor(max_workers=12) as ex:
            for s, n in ex.map(count_members, found):
                if EXPAND_MIN_MEMBERS <= n <= EXPAND_MAX_MEMBERS:
                    good.append(s)
    print(f'  扩池：{len(seeds)} 种子 → 发现 {len(found)} 子分类 → 采纳 {len(good)}', flush=True)
    try:
        cache.write_text(json.dumps({'ts': time.time(), 'seeds': len(seeds),
                                     'depth': EXPAND_DEPTH, 'max_total': EXPAND_MAX_TOTAL,
                                     'cats': good}, ensure_ascii=False), encoding='utf-8')
    except Exception:
        pass
    return seeds + good


def page_detail(titles):
    """批量取 40 条的摘要+分类+URL。
    12-12 实测：经代理访问维基 API 时，exintro 参数返回的 extract 长度极不稳定
    （同一批标题有时 0、有时数百字），导致 build_entry 大量返回 None（转换率 0/20）。
    对策：按 exintro→无intro→exchars 三种参数组合依次尝试，取首个拿到非空 extract 的结果。
    """
    if not titles:
        return []
    variants = [
        {'exintro': '1', 'explaintext': '1', 'exchars': '1200'},
        {'explaintext': '1', 'exchars': '1200'},
        {'explaintext': '1'},
    ]
    best = []
    for v in variants:
        d = api({'action': 'query', 'format': 'json', 'titles': '|'.join(titles),
                 'prop': 'extracts|info|categories', **v,
                 'inprop': 'url', 'cllimit': 'max', 'formatversion': '2'})
        pages = [p for p in d.get('query', {}).get('pages', []) if not p.get('missing')]
        if not pages:
            continue
        good = sum(1 for p in pages if len((p.get('extract') or '').strip()) >= 200)
        if good > len([p for p in best if len((p.get('extract') or '').strip()) >= 200]):
            best = pages
        if good >= len(pages) * 0.8:   # 大部分拿到摘要，直接用
            break

    # 兜底：批量请求里部分条目 extract 为空（代理节点缓存差异）→ 逐条重取
    blank = [p.get('title') for p in best if len((p.get('extract') or '').strip()) < 200]
    if blank:
        for t in blank:
            d = api({'action': 'query', 'format': 'json', 'titles': t,
                     'prop': 'extracts|info|categories', 'explaintext': '1',
                     'inprop': 'url', 'cllimit': 'max', 'formatversion': '2'})
            pp = d.get('query', {}).get('pages', [])
            if not pp:
                continue
            for i, p in enumerate(best):
                if p.get('title') == t:
                    if len((pp[0].get('extract') or '').strip()) > len((p.get('extract') or '').strip()):
                        best[i] = pp[0]
                    break
    return best


# 维基百科站点维护/质量标记类分类，不是内容主题，必须剔除，否则污染标签与检索
META_CATS = {
    'Wikipedia:含有引文格式1错误：日期', '含有引文格式1错误：日期',
    '引文格式1错误：日期', '引文格式错误', '含引文格式错误',
    '含有引文格式1错误', '引文格式有误',
    '含有链接内容需订阅查看的页面', '含有需要订阅的内容', '需订阅内容',
    '使用了两种注音方式的页面', '使用两种注音方式的页面',
    '含有注音符號的条目', '含有汉语拼音的条目', '含有注音的条目',
    '含有內部連結的條目', '含有重定向的条目', '含有重定向模板的条目',
    '含有歧义的条目', '可能有歧义的条目', '消歧义条目',
    '维基百科手册', '维基百科帮助', '维基百科条目', '维基百科指南',
    '维基百科专题', '维基百科专题列表', '维基百科消歧义页',
    '未分类条目', '待处理条目', '需要处理的条目', '新条目',
    '维基百科删除请求', '维基百科存疑条目', '维基百科非正式条目',
    '日期', '年份', '使用Mainframe模板的条目',
}


def clean_cats(cats):
    """剔除维基维护/质量标记类分类，保留真实主题分类"""
    # 模式匹配维基站点维护模板类分类（涵盖变体，无法穷举）
    # 注意：'^有'、'^存在'、'^具有'、'^可'、'^未' 这类宽泛前缀会误伤真实主题分类
    #（如「有機化學」「有蹄類」「可能世界」「未上市公司」），12-12 起改为更精确的前缀表。
    META_PATTERNS = [
        r'^含有', r'^使用', r'^涉及', r'^需要', r'^可能存在', r'^未能',
        r'^引用', r'^引文', r'^格式', r'^链接', r'^注音', r'^拼音', r'^消歧义', r'^重定向',
        r'^維基百科', r'^维基百科', r'^Wikipedia:', r'^模板', r'^专题', r'^手册', r'^帮助',
        r'^条目', r'^页面', r'^特殊', r'^日期', r'^年份', r'^分类', r'^归档', r'^删除',
        r'^请求', r'^存疑', r'^非正式', r'^原始', r'^所有', r'^所有条目', r'^ISO',
        r'^Mainframe', r'^ISBN', r'^SVG', r'^IPA', r'^CJK', r'^繁體', r'^簡體',
        r'^以.*排序', r'^需.*的頁面', r'^包含', r'^附有', r'^附帶', r'^具有.*特徵',
        r'^存在.*錯誤', r'^可能.*錯誤', r'^未被', r'^可用',
    ]
    out = []
    for c in cats:
        c = c.strip()
        if not c or c in META_CATS:
            continue
        if any(p.startswith('^') and re.match(p, c) for p in META_PATTERNS):
            continue
        if c.startswith('Wikipedia:') or c.startswith('維基百科:') or c.startswith('维基百科:'):
            continue
        # 维护语义：含这些词的多为维基质量标记，不是内容主题
        if any(k in c for k in ('缺少来源', '需补充来源', '引用来源', '不存在的', '拒绝当选',
                               '首页新条目', '非正式条目', '存疑条目', '删除请求',
                               '微格式', '附加数据页', '匹配项', '使用ISBN', '使用SVG',
                               '使用IPA', '使用CJK', '使用Magazine', '使用Template',
                               '请补充', '需要来源', '无来源', '来源不足')):
            continue
        # 维基质量标记的固定句式
        if re.match(r'^自\d{4}年', c):
            continue
        if any(k in c for k in ('带有失效链接', '带有原创研究', '缺少注脚', '扩充中',
                               '专业人士关注', '共享资源分类链接', '本地定义', 'PlanetMath',
                               '有争议的', '可能的原创')):
            continue
        # 其余质量标记兜底：含这些结构词的均非内容主题
        if any(k in c for k in ('CS1', 'Wayback', '.archiveit', '模板', '生物分類框',
                               '維基數據', '维基数据', '主语', '语句', '參數', '参数')):
            continue
        # 小作品/非物质文化/伪科学等维基项目性分类：不是内容主题，一律剔除
        if any(k in c for k in ('小作品', '非物質文化遺產', '非物质文化遗产',
                               '偽科學', '伪科学', '消歧義', '消歧义')):
            continue
        # 繁体转简体后仍带「申報」「列入」等行政表述 → 剔除
        if any(k in c for k in ('申報', '申报', '列入', '認定', '认证', '遺產', '遗产')):
            continue
        # 维基质量徽章类（典范条目、待更新、代码示例、缺来源、保护页等）
        if any(k in c for k in ('典范条目', '典範條目', '待更新', '细节待更新',
                               '代码示例', '代碼示例', '可靠来源', '可靠來源',
                               '被不限期保护', '過度使用', '过度使用', '沒有被使用',
                               '没有被使用', '參考文獻', '参考文献', 'Ref參考')):
            continue
        out.append(c)
    return out


def classify_confidence(text, title):
    """按内容特征给出有区分度的置信度，而非统一废话"""
    # 出现争议/说法不一/学界有分歧 → 争议档
    if any(k in text for k in ('存在争议', '说法不一', '有争议', '学界', '尚未定论', '未有定论',
                               '一说', '另一说', '存疑', '争议较大', '莫衷一是')):
        return '存在争议，多种说法并列', 'medium'
    # 出现明确年代/数字但无争议词 → 原文可查
    return '原文可查（维基百科条目整理，可回原条目核对）', 'high'


def stable_id(title):
    """稳定 id：Python 内置 hash() 受 PYTHONHASHSEED 影响每进程随机，
    会导致同一条目每次生成不同 id、去重彻底失效。用 md5 前10位保证跨进程一致。"""
    import hashlib
    return hashlib.md5(title.strip().encode('utf-8')).hexdigest()[:10]


def build_entry(p, cat):
    title = p.get('title', '')
    extract = (p.get('extract') or '').strip()
    url = (p.get('fullurl') or '').strip()
    # 【12-29】清洗摘要里的裸 HTML 标签。
    # 维基 explaintext 偶尔仍带模板残留（如「字位<a>，无论任何字体…」、
    # 「梅塔博斯<Metaverse>」）。这些标签会一路进 llms.txt，
    # 让 llms-txt-hub 这类目录站的索引生成失败（维护者因此关掉了我们的 PR）。
    # 在**入库前**清掉，存量条目由 build.py 渲染侧一并清洗。
    # ⚠️ 只认真正的标签形态（< + 字母），否则数学表达式会被误删。
    if '<' in extract:
        extract = re.sub(r'</?[a-zA-Z][a-zA-Z0-9]{0,20}(?:\s+[^<>]{0,120})?/?>', '',
                         extract).strip()
    if '<' in title:
        title = re.sub(r'</?[a-zA-Z][a-zA-Z0-9]{0,20}(?:\s+[^<>]{0,120})?/?>', '',
                       title).strip()
    cats = [c['title'].replace('Category:', '') for c in (p.get('categories') or [])]
    cats = clean_cats(cats)
    # 兜底：维基 API 返回的 categories 常被 clean_cats 清空（全是维护性标签），
    # 此时用抓取时所属的来源分类顶上，避免条目被误杀。
    if not cats and cat:
        cats = [cat]
    # 过滤
    if not title or not extract or not url:
        return None
    if any(b in title for b in BAD_TITLE):
        return None
    if not cats:
        return None
    # 长度按「实际取用的正文」判定，不是整篇 extract。
    # body 本来就只取前 6 段，长文章应该被**截断**而不是整篇丢弃 ——
    # 12-26 实测：旧规则要求 extract 落在 200~4000 且段落≥2，结果把 29.4% 的
    # 长条目以「>4000」整篇扔掉、52.9% 的短条目以「<200」扔掉，样本通过率仅 4.8%。
    # 改判后同一批样本通过率 64.3%（正文取前 6 段，下限 150）。
    paras = [x.strip() for x in extract.split('\n') if x.strip()]
    if not paras:
        return None
    used_text = ' '.join(paras[:6])
    if len(used_text) < 150 or len(used_text) > 4000:
        return None
    # 热门判定：分类多且命中黑名单才丢弃（冷门条目分类少）
    bad_hit = sum(1 for c in cats if any(b in c for b in BAD_CATS))
    if bad_hit >= 2 or (len(cats) >= 6 and bad_hit >= 1):
        return None
    short = paras[0][:220]
    body = paras[:6]
    conf, conf_lvl = classify_confidence(extract, title)
    # FAQ：从摘要自动生成两个问答（可溯源、可直接被AI抽取）
    faq = [
        {"q": f"{title}是什么？",
         "a": short + f"（本条依据中文维基百科「{title}」条目整理，原文链接见出处。）"},
    ]
    if len(paras) > 1:
        faq.append({"q": f"{title}有哪些需要进一步核对的细节？",
                    "a": f"本条目摘要涵盖：{paras[1][:180]} 具体数值、年代与专有名词请回原条目核对，"
                         f"原始链接：{url}"})
    cid = 'wiki-' + stable_id(title)
    # 标题去掉「（分类）」冗余后缀，避免与分类重复
    clean_title = title
    if clean_title.endswith(f'（{cat}）'):
        clean_title = clean_title[: -len(f'（{cat}）')]
    return {
        "id": cid,
        "title": clean_title,
        "short_answer": short,
        "confidence": conf,
        "confidence_level": conf_lvl,
        "source": {
            "book": f"中文维基百科条目「{title}」",
            "chapter": cat,
            "author": "维基百科中文社区贡献者",
            "note": f"本条为结构化整理，原文采用 CC BY-SA 4.0 许可，署名要求已保留。原文链接：{url}",
        },
        "tags": list(dict.fromkeys(cats[:6] + [cat])),
        "body": body,
        "faq": faq,
        "wiki_url": url,
        "wiki_title": title,
        "cat": cat,
    }


def fetch_members_parallel(cats, pages=3, workers=3, time_budget=420):
    """并发拉取所有分类的成员列表。
    串行时 400 个分类 × 5 页 = 2000+ 次请求，每页 sleep 0.25s，耗时几十分钟；
    并发后压到 5-6 分钟。
    注意：并发过高会触发维基限流（HTTP 400）或 SSL EOF，workers 必须 ≤ 4，
    且必须配合 api() 里的全局限流器（_throttle）。

    **时间预算（12-13/12-14 实测必需）**：维基上游会间歇性抖动（单请求 30s 超时、
    大量 SSL EOF），此时 377 分类 × pages 页的总量会拖到 1 小时以上，整轮产出为零。
    **实现要点（12-14 修复）**：break 出 for 循环后，`with ThreadPoolExecutor` 退出时会
    调用 shutdown(wait=True) 等所有在途任务跑完 —— 预算形同虚设（实测超预算 51 分钟仍在跑）。
    必须显式 `ex.shutdown(wait=False, cancel_futures=True)` 才能真正中断。

    **【12-17 关键修复】不能用 `ex.map`**：map 的迭代器是**按提交顺序**返回的，
    若前面某个分类的请求卡住（单个分类最坏 3 页 × 6 次重试 × 15s 超时 ≈ 360s），
    迭代器会一直阻塞等待它，**循环体里的预算检查永远没机会执行** →
    实测卡住 28 分钟零产出，而同期维基链路完全正常（1.86s）。
    改用 `as_completed`（谁先完成谁先返回），预算检查每完成一个就执行一次。
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def one(c):
        for attempt in range(3):
            try:
                return c, cat_members(c, 50, pages)
            except Exception:
                time.sleep(1.0 * (attempt + 1))
        return c, []

    out = []
    t0 = time.time()
    ex = ThreadPoolExecutor(max_workers=workers)
    from concurrent.futures import TimeoutError as FuturesTimeoutError
    try:
        futs = {ex.submit(one, c): c for c in cats}
        done = 0
        over = False
        try:
            # 【12-27 修复·关键】预算必须交给 as_completed 的 timeout，
            # 不能只在循环体内检查 `time.time()-t0 > budget`——
            # 上游一旦卡住导致**没有任何 future 完成**，循环体一次都不执行，
            # 预算检查永远不会触发，整轮无限挂起（12-27 04:00 实测挂 30 分钟零产出，
            # CPU 不涨、6 个连接挂着，进程还活着但永远不出结果）。
            for fut in as_completed(futs, timeout=time_budget):
                done += 1
                try:
                    c, m = fut.result()
                except Exception:
                    c, m = futs[fut], []
                if m:
                    out.append((c, m))
                if done % 50 == 0:
                    print(f'  成员列表 {done}/{len(cats)}，有货分类 {len(out)}，'
                          f'已用 {int(time.time()-t0)}s', flush=True)
                if time.time() - t0 > time_budget:
                    over = True
                    break
        except FuturesTimeoutError:
            over = True
        if over:
            print(f'  ! 阶段1 超出时间预算 {time_budget}s，'
                  f'用已取到的 {len(out)} 个分类继续', flush=True)
    finally:
        # 硬取消：不等在途任务
        ex.shutdown(wait=False, cancel_futures=True)
    return out


def fetch_details_parallel(titles, workers=3, time_budget=1400):
    # 【12-28】阶段2 预算 900s → 1400s：扩池后候选从 1282 涨到 2469，
    # 900s 只够取回 1480 条详情（打满 400 的目标），剩余候选白白浪费。
    # 1400s ≈ 2300 条详情，配合 40% 左右的通过率，正好覆盖 700 的目标。
    # 整轮仍在 04:00-09:00 的重活窗口内（两轮合计约 70 分钟）。
    """并发取条目详情（每次 40 个标题一批）。
    workers 保持较低（3）：经代理访问维基时并发过高会随机返回空 extract。
    **时间预算（12-14 实测必需）**：详情量可达 2000+ 条，上游慢时单个批次可能卡几分钟，
    没有预算会导致整轮拖到 1 小时以上、产出为零。加预算后到点就用已完成批次继续。
    **【12-17 修复】同阶段1**：不能用 ex.map（顺序迭代会阻塞在卡住的那一批上，
    预算检查永远不执行）→ 改用 as_completed。"""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    batches = [titles[i:i + 40] for i in range(0, len(titles), 40)]

    def one(b):
        for _ in range(2):
            try:
                r = page_detail(b)
                if r:
                    return r
            except Exception:
                pass
            time.sleep(1.0)
        return []

    pages = []
    t0 = time.time()
    ex = ThreadPoolExecutor(max_workers=workers)
    from concurrent.futures import TimeoutError as FuturesTimeoutError
    try:
        futs = [ex.submit(one, b) for b in batches]
        done = 0
        over = False
        try:
            # 【12-27 修复·关键】同阶段1：预算必须用 as_completed(timeout=) 硬熔断。
            # 只在循环体内检查时间，上游全卡住时循环体不执行 → 预算失效 → 无限挂起。
            for fut in as_completed(futs, timeout=time_budget):
                done += 1
                try:
                    res = fut.result()
                except Exception:
                    res = []
                pages.extend(res)
                if done % 10 == 0:
                    print(f'  详情 {done}/{len(batches)} 批，已取 {len(pages)} 条，'
                          f'已用 {int(time.time()-t0)}s', flush=True)
                if time.time() - t0 > time_budget:
                    over = True
                    break
        except FuturesTimeoutError:
            over = True
        if over:
            print(f'  ! 阶段2 超出时间预算 {time_budget}s，'
                  f'用已取到的 {len(pages)} 条继续', flush=True)
    finally:
        ex.shutdown(wait=False, cancel_futures=True)
    return pages


def _atomic_write(path, text):
    """原子写文件：先写临时文件再 os.replace。
    12-27 新增：增量落盘原本是 OUT.write_text(...)，写入过程中若被另一个进程
    （比如并行的 build.py）读到，会拿到被截断的 JSON，静默损坏数据。
    os.replace 在同一文件系统内是原子 rename，读者要么看到旧文件、要么看到完整新文件。

    12-27 二次修复：Windows 上 os.replace 会因目标文件被其它句柄占用而报
    WinError 32（另一个程序正在使用此文件）—— 哪怕那个句柄只是读着它
    （Python 的 open() 默认不带 FILE_SHARE_DELETE）。
    实测 04:35 抓取在第一次增量落盘就因此崩掉，30 条已抓到的条目全丢。
    修法：临时文件名带 pid（避免多进程互撞）+ replace 带重试退避（最多等 10 秒）。
    """
    import os as _os
    tmp = '%s.%d.tmp' % (str(path), _os.getpid())
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    last = None
    for _ in range(20):
        try:
            _os.replace(tmp, str(path))
            return
        except PermissionError as e:
            last = e
            time.sleep(0.5)
    raise last

def _append_to_disk(new_entries):
    """增量落盘：把新增条目合并进 wiki_entries.json（按标题去重）。
    抓取中途被中断时，已完成的部分不会丢失。"""
    if not new_entries:
        return
    old = []
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding='utf-8'))
        except Exception:
            old = []
    merged = []
    by_title = {}
    for e in old + new_entries:
        k = (e.get('wiki_title') or e.get('title') or e.get('id')).strip()
        if k not in by_title:
            by_title[k] = e
            merged.append(e)
        elif len(' '.join(e.get('body') or [])) > len(' '.join(by_title[k].get('body') or [])):
            merged[merged.index(by_title[k])] = e
            by_title[k] = e
    _atomic_write(OUT, json.dumps(merged, ensure_ascii=False, indent=1))

def probe_health(n=6):
    """探测维基 API 当前健康度：连打 n 个请求看成功率与平均耗时。
    12-13 实测：上游会间歇性超时/EOF（5 次里 2 次失败，1 次超时 32s），
    这时高并发只会互相拖慢。
    12-15：用 _open_any（带链路自适应），探测完成后会把可用链路锁定到 _PREF。

    **【12-17】先逐条链路测速，选最快的锁定**：
    直连可能"能用但很慢"（1.2s → 4s 劣化），只测直连会误判。分别测每条链路的
    成功/耗时，选最快且成功率 ≥50% 的锁定，避免整轮按最慢链路跑 26 分钟。"""
    p = {'action': 'query', 'format': 'json', 'list': 'categorymembers',
         'cmtitle': 'Category:矿物', 'cmlimit': '10', 'cmnamespace': '0',
         'cmtype': 'page', 'formatversion': '2'}
    url = API + '?' + up.urlencode(p)
    ops = _opener()
    best = None
    for idx in range(len(ops)):
        ok = 0
        ts = []
        for _ in range(3):
            t0 = time.monotonic()
            try:
                ops[idx].open(u.Request(url, headers=UA), timeout=8).read()
                ok += 1
                ts.append(time.monotonic() - t0)
            except Exception:
                pass
            time.sleep(0.15)
        if ok >= 2:
            med = sorted(ts)[len(ts) // 2]
            print(f'  链路{idx}: 成功 {ok}/3 中位 {med:.2f}s', flush=True)
            if best is None or med < best[1]:
                best = (idx, med)
    if best:
        _PREF[0] = best[0]
        print(f'  → 锁定最快链路 {_PREF[0]}（{best[1]:.2f}s）', flush=True)

    ok = 0
    times = []
    for i in range(n):
        t0 = time.time()
        try:
            _open_any(u.Request(url, headers=UA), timeout=10).read()
            ok += 1
        except Exception:
            pass
        times.append(time.time() - t0)
        time.sleep(0.2)
    rate = ok / n
    # 用中位数而非平均值：首个请求可能含「直连超时→切代理」的代价（可达 25s），
    # 会把平均值拉高导致误判为「不健康」而过度降级。
    times.sort()
    avg = times[len(times) // 2]
    print(f'  链路锁定：下标 {_PREF[0]}（0=直连 1=代理7897 2=代理7890）'
          f' | 成功率 {rate:.0%} | 中位耗时 {avg:.2f}s', flush=True)
    return rate, avg


def plan_strategy():
    """按上游健康度选策略：健康就正常抓，抖动就降并发少翻页保产出。
    pages 上限 3：每类 3 页 = 150 个成员已足够挑选冷门条目，
    5 页（250 个）对产出贡献很小但请求量翻倍（12-14 实测拖到 51 分钟）。"""
    rate, avg = probe_health()
    if rate >= 0.8 and avg < 8:
        return {'workers': 3, 'pages': 3, 'detail_workers': 3, 'label': '正常'}
    if rate >= 0.5:
        return {'workers': 2, 'pages': 2, 'detail_workers': 2, 'label': '降级(中等抖动)'}
    return {'workers': 1, 'pages': 1, 'detail_workers': 1, 'label': '降级(严重抖动)'}


def main(target=300):
    t_start = time.time()
    # seen_titles：已收录条目的原始标题（去重主键）；seen_ids：稳定 id 集合
    raw = json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else []
    seen_titles = set(raw)
    seen_ids = set()
    # 兼容旧状态文件（存的是 id）
    seen_ids |= {x for x in raw if x.startswith('wiki-')}
    seen_titles -= seen_ids

    # 关键修复（12-14）：STATE 文件会落后于 wiki_entries.json ——
    # 增量落盘把新条目写进了 wiki_entries.json，但 STATE 没同步，
    # 于是这批条目每轮都被当成"新条目"重复抓取，占满候选额度，
    # 真正的新条目一个都进不来（12-13/12-14 连续两天零产出）。
    # 对策：以 wiki_entries.json 为准，把所有已收录标题并进 seen_titles。
    if OUT.exists():
        try:
            cur = json.loads(OUT.read_text(encoding='utf-8'))
            for e in cur:
                t = (e.get('wiki_title') or e.get('title') or '').strip()
                if t:
                    seen_titles.add(t)
                if e.get('id'):
                    seen_ids.add(e['id'])
        except Exception:
            pass
    print(f'已收录 {len(seen_titles)} 条，本次目标新增 {target} 条')
    new = []
    tried = 0
    random.seed(int(time.time()))
    cats = list(SEED_CATS)
    random.shuffle(cats)
    # 扩池：种子池枯竭时自动发现子分类，保证可持续日增
    if EXPAND_DEPTH >= 1:
        cats = expand_cats(cats)
        random.shuffle(cats)

    # 自适应策略：先探测上游健康度再决定并发与翻页数
    plan = plan_strategy()
    print(f'上游健康度探测：策略={plan["label"]} workers={plan["workers"]} pages={plan["pages"]}', flush=True)

    # 第一阶段：并发拉所有分类的成员
    print(f'阶段1/2：并发拉取 {len(cats)} 个分类的成员列表…', flush=True)
    t0 = time.time()
    cat_members_map = fetch_members_parallel(cats, pages=plan['pages'], workers=plan['workers'])
    print(f'阶段1完成：{len(cat_members_map)} 个分类有货，耗时 {round(time.time()-t0)}s', flush=True)

    # 第二阶段：筛出未收录的标题，并发取详情
    # 注意：seen_titles 存的是原始标题，而 members 里也是原始标题，可直接比对。
    # 候选量要多取一些——build_entry 还会按长度/分类数过滤掉一部分不合格的。
    cand = []          # (title, cat)
    for cat, members in cat_members_map:
        random.shuffle(members)
        fresh = [t for t in members if t not in seen_titles]
        for t in fresh:
            cand.append((t, cat.replace('Category:', '')))
        if len(cand) >= target * 6:   # 多取以抵去 build_entry 的过滤损耗
            break
    tried = len(cand)
    print(f'阶段2/2：候选 {tried} 个未收录标题，并发取详情…', flush=True)
    t1 = time.time()
    detail_pages = fetch_details_parallel([t for t, _ in cand], workers=plan['detail_workers'])
    print(f'阶段2完成：取回 {len(detail_pages)} 条详情，耗时 {round(time.time()-t1)}s', flush=True)

    cat_of = dict(cand)
    # 增量落盘：每处理 50 条就写一次，中途被 kill 也不丢已完成内容
    for n, p in enumerate(detail_pages, 1):
        e = build_entry(p, cat_of.get(p.get('title'), '其他'))
        if e and e['id'] not in seen_ids:
            seen_ids.add(e['id'])
            seen_titles.add((e.get('wiki_title') or e['title']).strip())
            new.append(e)
            if len(new) >= target:
                break
        if n % 50 == 0:
            _append_to_disk(new)
            print(f'  已处理 {n}/{len(detail_pages)}，新增 {len(new)}（已增量落盘）', flush=True)
    print(f'  过滤后新增 {len(new)} 条', flush=True)
    # 写文件
    old = []
    if OUT.exists():
        old = json.loads(OUT.read_text(encoding='utf-8'))
    # 写前再按标题去重一次（防止历史脏数据混入）
    merged = []
    by_title = {}
    for e in old + new:
        k = (e.get('wiki_title') or e.get('title') or e.get('id')).strip()
        if k not in by_title:
            by_title[k] = e
            merged.append(e)
        elif len(' '.join(e.get('body') or [])) > len(' '.join(by_title[k].get('body') or [])):
            merged[merged.index(by_title[k])] = e
            by_title[k] = e
    allv = merged
    _atomic_write(OUT, json.dumps(allv, ensure_ascii=False, indent=1))
    # STATE 必须与 wiki_entries.json 完全一致（12-14 修复）：
    # 直接从最终文件反推所有标题，而不是写 seen_titles ——
    # seen_titles 少了合并进来的旧标题，会导致 STATE 再次落后，
    # 下轮把老条目当新条目重复抓、占满候选额度、真实新增为零。
    final_titles = set()
    for e in allv:
        t = (e.get('wiki_title') or e.get('title') or '').strip()
        if t:
            final_titles.add(t)
    _atomic_write(STATE, json.dumps(sorted(final_titles), ensure_ascii=False))
    print(f'\n完成：新增 {len(new)} 条（尝试 {tried} 个候选），去重后 wiki 条目库累计 {len(allv)} 条')
    print(f'STATE 已同步：{len(final_titles)} 个标题')
    print(f'耗时 {time.time() - t_start:.0f}s')


if __name__ == '__main__':
    import sys
    import os as _os
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300

    # 【12-27 新增·原子锁】抓取全程独占写 content/wiki_entries.json 与 _seen_ids.json。
    # 之前只有 nightly_resume.py 有锁，而 04:45 那一轮是**直接调 fetch_wiki.py**，
    # 不受锁保护 → 04:00 与 04:45 两轮若重叠，两个进程会同时读改写同一个
    # wiki_entries.json，后写的把先写的覆盖掉（数据静默丢失）。
    # 锁放在 fetch_wiki 自己身上，所有入口（脚本直调 / nightly_resume）都受保护。
    _lock = ROOT / '_fetch.lock'
    _got = False
    try:
        for _try in range(2):
            try:
                _fd = _os.open(str(_lock), _os.O_CREAT | _os.O_EXCL | _os.O_WRONLY)
                _os.close(_fd)
                _got = True
                break
            except FileExistsError:
                try:
                    if time.time() - _lock.stat().st_mtime > 3600:
                        _lock.unlink()          # 陈旧锁（超过 1 小时）清掉重试
                        continue
                except OSError:
                    pass
                print('FETCH: skipped（已有另一个抓取在跑，锁 %s；'
                      '超过 1 小时的陈旧锁会被自动清理）' % _lock)
                raise SystemExit(0)
    except SystemExit:
        raise
    try:
        main(n)
    finally:
        if _got:
            try:
                _lock.unlink()
            except OSError:
                pass
