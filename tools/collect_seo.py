# -*- coding: utf-8 -*-
"""收录与流量数据采集：多搜索引擎收录检测 + 站点自检
输出：_seo_data.json（不入库，供邮件汇报）
"""
import urllib.request as u
import urllib.parse as up
import json
import re
import ssl
from pathlib import Path
from datetime import datetime

ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
SITE = 'https://feng20100326.github.io/obscure-knowledge'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

# 12-15 实测：本机到 GitHub 的链路会断（Clash TUN fake-IP 198.18.x.x，github.com 本身也连不上），
# 此时直连全部失败。7897 端口的链路通常还活着 → 加代理兜底，重试时自动切换。
PROXY_PORTS = ['127.0.0.1:7897', '127.0.0.1:7890']


def _openers():
    """[直连 opener, 代理 opener(7897), 代理 opener(7890)]"""
    ops = [u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX))]
    for p in PROXY_PORTS:
        ops.append(u.build_opener(
            u.ProxyHandler({'http': f'http://{p}', 'https': f'http://{p}'}),
            u.HTTPSHandler(context=CTX)))
    return ops


OPENERS = _openers()


def get(url, timeout=15):
    """直连优先，失败依次尝试代理端口（12-15：链路断时保证仍能采集到数据）"""
    last = ''
    for i, op in enumerate(OPENERS):
        try:
            req = u.Request(url, headers=UA)
            r = op.open(req, timeout=timeout)
            return r.read().decode('utf-8', 'ignore'), r.status
        except Exception as e:
            last = f'__ERR__{type(e).__name__}: {str(e)[:80]}'
            if i == 0:
                continue
    return last, 0

def sitemap_url_count():
    """统计站点提交的 URL 总数：sitemap.xml 若为 sitemapindex 需展开所有分片"""
    sm, smcode = get(SITE + '/sitemap.xml')
    if smcode != 200:
        return 0, 0
    shards = re.findall(r'<sitemap>\s*<loc>(.*?)</loc>', sm, re.S)
    total = 0
    if shards:
        for sh in shards:
            name = sh.rstrip('/').split('/')[-1]
            sub, subcode = get(SITE + '/' + name)
            if subcode == 200:
                total += sub.count('<url>')
    else:
        total = sm.count('<url>')
    return total, len(shards)


def site_status():
    """站点可用性 + sitemap 完整性"""
    html, code = get(SITE + '/')
    up_ok = code == 200
    sm, smcode = get(SITE + '/sitemap.xml')
    urls, shards = sitemap_url_count()
    api, apicode = get(SITE + '/api/knowledge.json')
    llms, llcode = get(SITE + '/llms.txt')
    entry_ok = 0
    entry_total = 0
    if up_ok:
        seen = set(re.findall(r'href="(entries/[^"]+)"', html))
        entry_total = len(seen)
        for m in seen:
            _, c = get(SITE + '/' + m, timeout=10)
            if c == 200:
                entry_ok += 1
    return {
        '首页': code, 'sitemap': smcode, 'api': apicode, 'llms.txt': llcode,
        'sitemap_urls': urls, 'sitemap分片数': shards, '条目页可达': entry_ok,
        '首页可见条目链接': entry_total,
    }

def indexed_by(query, engine_name):
    """在搜索引擎查 site: 查询，返回是否收录 + 结果数"""
    res = {'引擎': engine_name, '收录': False, '条数': 0, '样例': []}
    if engine_name == 'Bing':
        url = 'https://www.bing.com/search?q=' + up.quote(f'site:feng20100326.github.io {query}')
        html, code = get(url)
        if code != 200:
            res['错误'] = html[:80]
            return res
        m = re.search(r'<span class="sb_count">([^<]+)</span>', html)
        if m:
            res['条数'] = m.group(1)
        # 结果区标题链接：直链 + Bing ck/a 跳转包装（base64 内含目标 URL）
        hits = set(re.findall(r'href="https://feng20100326\.github\.io/obscure-knowledge[^"]*"', html))
        for enc in re.findall(r'href="https://www\.bing\.com/ck/a\?[^"]*&amp;u=a1([A-Za-z0-9_\-%]+)[^"]*"', html):
            try:
                import base64
                raw = enc.replace('-', '+').replace('_', '/')
                raw += '=' * (-len(raw) % 4)
                dec = base64.b64decode(raw).decode('utf-8', 'ignore')
                if 'obscure-knowledge' in dec:
                    hits.add(dec)
            except Exception:
                pass
        res['条数数'] = len(hits)
        res['收录'] = len(hits) > 0
        res['样例'] = sorted(hits)[:5]
        # 12-26 修正：Bing 对 site: 查询经常忽略过滤条件，sb_count 是全站结果计数
        # （实测出现 "14,000,000 results"），与本站收录量无关。
        # 未命中站点时把它当收录量展示＝误导，必须清掉并说明。
        if res.get('条数') and not res.get('收录'):
            res['条数说明'] = 'Bing 未按 site: 过滤，该计数与本站无关，已不作为收录量展示'
            res['条数'] = ''
    elif engine_name == '百度':
        url = 'https://www.baidu.com/s?wd=' + up.quote(f'site:feng20100326.github.io {query}')
        html, code = get(url)
        if code != 200:
            res['错误'] = html[:80]
            return res
        hits = re.findall(r'feng20100326\.github\.io', html)
        res['收录'] = len(hits) > 0
        res['命中数'] = len(hits)
    elif engine_name == 'DuckDuckGo':
        url = 'https://html.duckduckgo.com/html/?q=' + up.quote(f'site:feng20100326.github.io {query}')
        html, code = get(url)
        if code != 200:
            res['错误'] = html[:80]
            return res
        hits = re.findall(r'feng20100326\.github\.io/obscure-knowledge[^"&]*', html)
        res['收录'] = len(hits) > 0
        res['条数数'] = len(set(hits))
        res['样例'] = sorted(set(hits))[:5]
    return res

def baidu_index_count():
    """百度收录量查询（site 指令的总数）。
    ⚠️ 12-20 实测：脚本直连百度会拿到反爬页（1438 字节固定，"百度安全验证 网络不给力"），
    所以这个值不可信。真实浏览器能过反爬（ego-lite 实测拿到正常结果页），
    但百度确实没收录我们（域名命中 0）。用户已明确放弃百度收录，此项仅作留档。"""
    url = 'https://www.baidu.com/s?wd=' + up.quote('site:feng20100326.github.io')
    html, code = get(url)
    if code != 200:
        return {'错误': html[:80]}
    if '安全验证' in html or '网络不给力' in html:
        return {'状态': '脚本直连被反爬拦截，本项不可测（需真实浏览器）',
                '真实情况': '12-20 用真实浏览器实测：百度未收录本站（域名命中 0）'}
    m = re.search(r'百度为您找到相关结果约?([\d,]+)', html)
    m2 = re.search(r'相关结果约[\d,]+', html)
    return {'收录量提示': m.group(1) if m else (m2.group(0) if m2 else '未取到')}


def discovery_channels():
    """Agent 发现通道状态 —— 这才是核心指标（外部 AI 怎么主动发现我们）。
    12-20 起替代误导性的「搜索引擎收录 0/3」：那项因百度反爬而恒为 0，且用户已放弃百度。
    数据来自 tools/_discover_log.json（收录推广任务持续更新）。"""
    out = []
    log = ROOT / 'tools' / '_discover_log.json'
    prs = []
    if log.exists():
        try:
            d = json.loads(log.read_text(encoding='utf-8'))
            prs = d.get('已突破') or []
        except Exception:
            prs = []
    # 已提交的 PR（从推广日志读）
    for item in prs:
        out.append({'通道': item.split('（')[0].strip(),
                    '状态': '已提交' if '已创建' in item else '已推送',
                    '详情': item})
    # IndexNow 提交记录（真实反映主动推送）
    ix = ROOT / '_indexnow_log.json'
    if ix.exists():
        try:
            h = json.loads(ix.read_text(encoding='utf-8'))
            if h:
                last = h[-1]
                out.append({'通道': 'Bing IndexNow',
                            '状态': f"最近提交 {last.get('urls')} 个 URL，{last.get('ok_endpoints')}/{last.get('total_endpoints')} 端点接受",
                            '详情': last.get('time')})
        except Exception:
            pass
    # MCP 服务器（Agent 直接调用通道）
    out.append({'通道': 'MCP 服务器', '状态': '已发布（search_knowledge / get_entry / list_categories）',
                '详情': 'https://github.com/feng20100326/obscure-knowledge/tree/main/mcp'})
    return out

AGENT_ENDPOINTS = [
    ('api/manifest.json', 'Agent 冷启动清单'),
    ('api/search-index.json', '检索索引(含出处摘要)'),
    ('api/knowledge.json', '全库JSON'),
    ('api/knowledge.jsonl', 'RAG JSONL'),
    ('api/dataset.json', 'schema.org Dataset'),
    ('api/entry/hlm-jiageng.json', '单条JSON示例'),
    ('llms.txt', 'llmstxt.org 规范索引'),
    ('llms-full.txt', '全文合订索引'),
    ('llms-full-0.txt', '全文分册'),
    ('AGENTS.md', '引用规则'),
    ('cite.html', '引用页/BibTeX'),
    ('search.html', '站内搜索'),
    ('feed.xml', 'RSS'),
    ('sitemap.xml', 'sitemap索引'),
    ('robots.txt', 'robots'),
    ('md/hlm-jiageng.md', '单条Markdown'),
]


def _today_actions():
    """从 git 当日提交自动提取「今日动作」，避免邮件里出现与事实不符的默认文案"""
    import subprocess
    from datetime import datetime as _dt
    today = _dt.now().strftime('%Y-%m-%d')
    try:
        p = subprocess.run(['git', 'log', '--since', f'{today} 00:00', '--pretty=format:%h %s'],
                           cwd=str(ROOT), capture_output=True, text=True,
                           encoding='utf-8', errors='ignore', timeout=30)
        lines = [x.strip() for x in (p.stdout or '').split('\n') if x.strip()]
    except Exception:
        lines = []
    if not lines:
        return ['（今日无提交记录）']
    # 归纳：内容批次 / 修复 / 监控
    batch = [x for x in lines if x.startswith(today[5:]) or 'auto:' in x or '批量' in x]
    fixes = [x for x in lines if any(k in x for k in ('fix', '修复', 'perf', 'feat'))]
    acts = []
    if batch:
        acts.append(f'内容批次 {len(batch)} 次提交（最近：{batch[-1].split(" ", 1)[-1][:40]}）')
    if fixes:
        acts.append(f'工程修复 {len(fixes)} 项（{fixes[0].split(" ", 1)[-1][:50]} 等）')
    if not acts:
        acts.append(f'今日提交 {len(lines)} 次')
    return acts


def agent_channels():
    """实测每个 Agent 消费端点的 HTTP 状态——这是本库的核心可用性指标
    大文件（knowledge.json / jsonl）需要更长超时，否则会误报为不可达"""
    TIMEOUTS = {
        'api/knowledge.json': 120,
        'api/knowledge.jsonl': 120,
        'api/search-index.json': 90,
        'llms.txt': 90,
        'llms-full-0.txt': 90,
        'api/entry/hlm-jiageng.json': 30,
    }
    out = {}
    for path, desc in AGENT_ENDPOINTS:
        _, code = get(SITE + '/' + path, timeout=TIMEOUTS.get(path, 30))
        if code == 0:  # 超时或瞬时失败，再试一次
            _, code = get(SITE + '/' + path, timeout=TIMEOUTS.get(path, 30))
        out[f'{path} ({desc})'] = code
    return out


def content_assets():
    """内容资产统计：条目数、唯一标题数（必须相等）、分类数、置信度分布"""
    import json as _json
    try:
        _txt, _code = get(SITE + '/api/search-index.json', timeout=40)
        idx = _json.loads(_txt)
        ents = idx.get('entries', [])
        titles = {e.get('title') for e in ents}
        cats = {e.get('cat') for e in ents}
        dist = {}
        for e in ents:
            k = (e.get('confidence') or '')[:12]
            dist[k] = dist.get(k, 0) + 1
        dist_s = '，'.join(f'{v}条 {k}' for k, v in
                           sorted(dist.items(), key=lambda kv: -kv[1])[:4])
        shards = len(list((ROOT / 'static').glob('llms-full-*.txt')))
        return {
            'total': idx.get('total'),
            '唯一标题': len(titles),
            '分类数': len(cats),
            '置信度分布': dist_s,
            'sitemap_urls': sum(len(re.findall(r'<url>', f.read_text(encoding='utf-8', errors='ignore')))
                                for f in (ROOT / 'static').glob('sitemap-*.xml')),
            'llms_full_分册': shards,
        }
    except Exception as e:
        return {'error': f'{type(e).__name__}: {str(e)[:80]}'}


def main():
    data = {
        '时间': datetime.now().strftime('%Y-%m-%d %H:%M'),
        '站点': SITE,
        '可用性': site_status(),
        '内容资产': content_assets(),
        'Agent通道': agent_channels(),
        '搜索引擎': [],
        '发现通道': discovery_channels(),
    }
    for eng in ('Bing', '百度', 'DuckDuckGo'):
        data['搜索引擎'].append(indexed_by('', eng))
    data['百度收录量'] = baidu_index_count()

    # 关键条目级收录检查
    key = []
    entries = json.loads((ROOT / 'content' / 'knowledge.json').read_text(encoding='utf-8'))['entries']
    for e in entries[:6]:
        key.append({'条目': e['title'][:40], 'id': e['id']})
    data['条目清单'] = key

    out = ROOT / '_seo_data.json'
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')

    # 今日动作：从 git 当日提交自动提取，不再用「未做内容改动」这种默认文案
    data['今日动作'] = _today_actions()
    # 增长历史：每次采集追加一行，供每日邮件画增长曲线
    hist_file = ROOT / '_growth_history.json'
    rows = []
    if hist_file.exists():
        try:
            rows = json.loads(hist_file.read_text(encoding='utf-8'))
        except Exception:
            rows = []
    ca = data.get('内容资产', {})
    rows.append({
        'date': datetime.now().strftime('%Y-%m-%d'),
        'time': datetime.now().strftime('%H:%M'),
        'total': ca.get('total'),
        'categories': ca.get('分类数'),
        'sitemap_urls': ca.get('sitemap_urls'),
        'agent_channels_ok': sum(1 for v in (data.get('Agent通道') or {}).values() if v == 200),
        'agent_channels_total': len(data.get('Agent通道') or {}),
    })
    # 同一天只保留最后一条
    seen_days = {}
    for r in rows:
        seen_days[r['date']] = r
    rows = [seen_days[d] for d in sorted(seen_days)][-30:]
    hist_file.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    data['增长历史'] = rows
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')

    print(json.dumps(data, ensure_ascii=False, indent=1)[:3000])
    return data

if __name__ == '__main__':
    main()
