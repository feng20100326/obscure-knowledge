# -*- coding: utf-8 -*-
"""Ming-Image 监控基线（每日 10:00）
监控三处：①知乎帖评论区 ②ModelScope 模型列表 ③hf-mirror Space
判定：出现「量化版权重 / ComfyUI 工作流 / 显存要求降低」= 重大进展才汇报，否则静默。

用法：python tools/ming_probe.py
"""
import json
import re
import ssl
import time
import urllib.request as u
from datetime import datetime
from pathlib import Path

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
STATE = ROOT / 'tools' / '_ming_state.json'
SITE = 'https://modelscope.cn/models?name=Ming-Image'
ZHIHU = 'https://www.zhihu.com/question/2111561440633024645'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OP = u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))
# 代理兜底：直连失败时切代理。**7897 优先**（12-15 实测 7890 链路已断、7897 正常）。
PROXY_PORTS = ['127.0.0.1:7897', '127.0.0.1:7890']
_PROXY_OPS = [u.build_opener(
    u.HTTPSHandler(context=CTX),
    u.ProxyHandler({'http': f'http://{p}', 'https': f'http://{p}'}),
) for p in PROXY_PORTS]

# 重大进展关键词
KEY_MAJOR = ('量化', 'GGUF', 'int8', 'int4', '4bit', '8bit', 'ONNX', 'ComfyUI', 'comfyui',
              '工作流', '显存', 'VRAM', '量化版权重')


def get(url, t=40, retries=2):
    """直连优先，失败依次切代理（7897 → 7890）重试。
    12-12 实测：hf-mirror 直连连续 SSL EOF，代理可通；12-15 实测 7890 链路已断，7897 正常。"""
    attempts = [OP] + _PROXY_OPS
    last = ''
    for i, op in enumerate(attempts):
        try:
            r = op.open(u.Request(url, headers=UA), timeout=t)
            return r.status, r.read().decode('utf-8', 'ignore')
        except u.HTTPError as e:
            # HTTP 错误（502 等）也算失败，换下一个链路重试
            last = f'HTTP {e.code}'
            if i < len(attempts) - 1:
                time.sleep(1.5)
                continue
            return e.code, ''
        except Exception as e:
            last = f'{type(e).__name__}: {str(e)[:80]}'
            if i < len(attempts) - 1:
                time.sleep(1.5)
                continue
            return 0, last
    return 0, last


def probe_zhihu():
    """知乎评论区。40362 = 风控拦截（非机器人问题），标记为 BLOCKED 不算异常"""
    c, b = get(ZHIHU)
    if c == 200 and '40362' not in b:
        # 提取评论文本
        texts = re.findall(r'"content":"(.{0,200}?)"', b)
        return {'status': 'OK', 'hits': len(texts), 'text': ' '.join(texts)[:600]}
    if c == 403 or '40362' in b:
        return {'status': 'BLOCKED', 'hits': 0, 'text': ''}
    return {'status': f'ERR{c}', 'hits': 0, 'text': ''}


def _parse_snapshot_text(txt):
    """从纯文本快照里解析仓库名 + 日期。
    12-26 修复：原来只提名字、不提日期 → 走文本兜底时 `dated` 为空，
    而新增判定要求「日期 >= 基线日期阈值」，于是**文本兜底永远报不出新增**。
    快照的卡片结构是：仓库名 / 描述 / 参数 / 框架标签 / 归属 / 日期 / 下载量 / 点赞数，
    日期在仓库名之后 5~7 行。
    """
    lines = [l.strip() for l in txt.split('\n')]
    names, dated = [], {}
    repo_re = re.compile(r'^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$')
    date_re = re.compile(r'^20\d{2}\.\d{2}\.\d{2}$')
    for i, l in enumerate(lines):
        if not repo_re.match(l):
            continue
        if l in names:
            continue
        names.append(l)
        for j in range(i + 1, min(i + 9, len(lines))):
            if date_re.match(lines[j]):
                dated[l] = lines[j]
                break
    return names, dated


def _fresh(path, max_hours=20):
    """快照文件是否够新。
    **12-26 修复**：`_ms_full.json` 一旦生成就长期存在，原逻辑只看 `exists()`，
    没有新鲜度校验 —— 12-20 生成的文件被之后的每一次运行照读不误，
    ModelScope 探测因此**连续 6 天读同一份陈旧数据**（新增模型全部看不见）。
    加了 20 小时上限：超过就当作没有，退回下一个来源。"""
    if not path.exists():
        return False
    try:
        age_h = (time.time() - path.stat().st_mtime) / 3600.0
        return age_h <= max_hours
    except OSError:
        return False


def probe_modelscope():
    """ModelScope 是 JS 渲染，纯 HTTP 拿不到内容。
    优先用 tools/_ms_full.json（由 ego-browser 的 _ms_full.mjs 生成，
    DOM 选择器直接取仓库名/日期/下载量，比纯文本回溯可靠）；
    其次退回 _ms_snapshot.txt；最后退回 HTTP 判定 JS_ONLY。
    **12-26 修复**：两个快照源都必须新鲜（见 _fresh），陈旧数据一律不采信。"""
    stale = []
    full = ROOT / 'tools' / '_ms_full.json'
    if full.exists():
        if not _fresh(full):
            stale.append('_ms_full.json')
        else:
            try:
                d = json.loads(full.read_text(encoding='utf-8'))
                ms = d.get('models') or []
                names = [m['repo'] for m in ms if m.get('repo')]
                dated = {m['repo']: (m.get('date') or '') for m in ms if m.get('repo')}
                if names:
                    return {'status': 'OK', 'models': names, 'text': '',
                            'total_shown': d.get('total'), 'count': len(names),
                            'dated': dated, 'source': '_ms_full.json',
                            'stale': stale,
                            'date_max': max([v for v in dated.values() if v] or [''])}
            except Exception:
                pass
    snap = ROOT / 'tools' / '_ms_snapshot.txt'
    if snap.exists():
        if not _fresh(snap):
            stale.append('_ms_snapshot.txt')
        else:
            txt = snap.read_text(encoding='utf-8', errors='ignore')
            names, dated = _parse_snapshot_text(txt)
            if names:
                return {'status': 'OK', 'models': names, 'text': txt[:2000],
                        'dated': dated, 'source': '_ms_snapshot.txt', 'stale': stale}
    c, b = get(SITE)
    if c != 200:
        return {'status': f'ERR{c}', 'models': [], 'text': '', 'dated': {},
                'source': 'http', 'stale': stale}
    links = re.findall(r'/models/([\w\-]+/Ming-Image[\w\-\.]*)', b)
    uniq = list(dict.fromkeys(links))
    return {'status': 'OK' if uniq else 'JS_ONLY', 'models': uniq, 'text': '',
            'dated': {}, 'source': 'http', 'stale': stale}


def probe_hf():
    c, b = get('https://hf-mirror.com/api/models?search=Ming-Image&limit=30', t=45)
    if c == 200:
        try:
            ms = json.loads(b)
            return {'status': 'OK', 'models': [m.get('id') for m in ms][:30]}
        except Exception:
            return {'status': 'PARSE_FAIL', 'models': []}
    return {'status': f'ERR{c}', 'models': []}


def main():
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    zh = probe_zhihu()
    ms = probe_modelscope()
    hf = probe_hf()

    prev = {}
    if STATE.exists():
        try:
            prev = json.loads(STATE.read_text(encoding='utf-8'))
        except Exception:
            prev = {}

    new_models = []
    old_models = set(prev.get('modelscope_models') or [])
    first_run = not prev.get('modelscope_models')
    # 护栏：ModelScope 是懒加载，本次解析到的数量可能少于上一次（页面没滚到底/综合排序变了）。
    # 若本次解析数明显少于**上一次实际观测到的条数**，说明数据不完整，此时不做"新增"判定，避免误报。
    #
    # 【12-27 修复】这里比较的对象必须换成 modelscope_last_count（上次实际观测数），
    # 不能用基线集合大小：基线已改为「见过即保留」的**并集**（只增不减），
    # 并集涨到 40 而每次只解析到 30 时，用并集比会永远判定为"残缺"，
    # 于是新增判定被彻底关掉。
    incomplete = False
    last_count = prev.get('modelscope_last_count') or len(prev.get('modelscope_models') or [])
    if ms['models'] and last_count:
        if len(ms['models']) < last_count * 0.8:
            incomplete = True
    # **按日期判定新增，不能用集合差集**（12-15 实测的重要修正）：
    # ModelScope 的列表排序是"综合排序"，不是按日期固定排序 —— 同一批模型在不同时间
    # 渲染顺序会变。12-15 就把 3 个早已存在的模型（日期 2026.09.25 / 2025.10.01 /
    # 2026.09.28）误判为新增，导致每天假警报。
    # 正确判定：模型名不在基线 **且** 其日期 >= 基线日期阈值（昨天/今早记录的日期）。
    baseline_date = prev.get('modelscope_date_max') or ''
    dated = ms.get('dated') or {}          # repo -> date
    if ms['models'] and not first_run and not incomplete:
        for m in ms['models']:
            if m in old_models:
                continue
            d = dated.get(m, '')
            # 日期未知 → 保守不报（宁可漏报不要误报）；日期 >= 基线最大日期 → 算新增
            if d and (not baseline_date or d >= baseline_date):
                new_models.append(m)

    # 判定重大进展（首轮只建基线，不报增量）
    major = []
    if not first_run and not incomplete:
        for m in new_models:
            if any(k.lower() in m.lower() for k in KEY_MAJOR):
                major.append(f'新模型（含量化/ComfyUI 关键词）：{m}')
    zh_new = ''
    if zh['status'] == 'OK' and prev.get('zhihu_text'):
        # 与上次比对是否有新内容
        if zh['text'] and zh['text'] != prev['zhihu_text']:
            zh_new = '知乎评论区内容有更新'
            if any(k in zh['text'] for k in ('量化', 'GGUF', 'ComfyUI', '工作流', '显存', 'int8', 'int4')):
                major.append('知乎评论区出现量化/ComfyUI/显存相关讨论')

    # 写 ModelScope 基线：**抓取不完整时必须合并，不能覆盖**（12-17 修复）
    # 12-16 那次因懒加载只解析到 17/30 个模型，基线被覆盖成残缺集合（丢了 Xylolabs），
    # 12-17 完整抓取时差集把它误判成「新增」→ 连续两天假警报。
    # 正确做法：incomplete 时取并集（并集只增不减），dated 与 date_max 同步合并。
    base_models = list(prev.get('modelscope_models') or [])
    base_dated = dict(prev.get('modelscope_dated') or {})
    cur_models = ms['models']
    cur_dated = ms.get('dated') or {}
    stale = ms.get('stale') or []
    # 数据陈旧 → 绝不覆盖基线（12-26 修复）：否则会用旧数据把新基线冲掉，
    # 下一次再比更乱。基线保持原样，并把陈旧情况如实报出去。
    if stale and not cur_models:
        pass
    else:
        # 【12-27 修复·关键】基线取**并集**，名字与日期都只增不减。
        # 原来这里是 `base_models = cur_models`（覆盖）：ModelScope 列表是"综合排序"，
        # 每次渲染出来的 30 个不完全相同 —— 某个模型今天没进渲染窗口，
        # 明天又出现时，名字不在基线里 → 被误判成"新增"（12-27 误报实例：
        # Xylolabs/Ming-Image-0.2-Design-GGUF，12-13 就发布了，12-14 我们已收录过）。
        # 「见过即保留」才能让新增判定真正只反映"第一次出现"。
        base_models = list(dict.fromkeys(base_models + cur_models))
        base_dated = {**base_dated, **cur_dated}
    date_max = max([v for v in base_dated.values() if v] or
                   [prev.get('modelscope_date_max') or ''])

    STATE.write_text(json.dumps({
        'time': now,
        'zhihu': zh,
        'modelscope_models': base_models,
        'modelscope_dated': base_dated,
        'modelscope_date_max': date_max,
        # 上一次实际观测到的条数（与「见过即保留」的并集分开存，
        # 用来判断本次解析是否残缺 —— 见 main() 里的 incomplete 判定）
        'modelscope_last_count': len(cur_models),
        'hf_models': hf['models'],
        'zhihu_text': zh['text'][:600],
    }, ensure_ascii=False, indent=1), encoding='utf-8')

    print(json.dumps({
        'time': now, 'zhihu': zh['status'], 'modelscope': ms['status'],
        'modelscope_count': len(ms['models']), 'first_run': first_run,
        'incomplete': incomplete, 'new_models': new_models,
        'modelscope_source': ms.get('source'),
        'modelscope_stale': ms.get('stale') or [],
        'hf': hf['status'], 'hf_count': len(hf['models']),
        'major': major, 'zhihu_changed': bool(zh_new),
    }, ensure_ascii=False, indent=1))
    return major


if __name__ == '__main__':
    main()
