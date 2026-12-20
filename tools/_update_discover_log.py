# -*- coding: utf-8 -*-
"""更新收录推广进展记录（12-20）。"""
import json
from pathlib import Path

P = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site\tools\_discover_log.json')
d = json.loads(P.read_text(encoding='utf-8'))

d['记录'].extend([
    {
        '时间': '2026-12-20 14:15',
        '目标站点': 'appcypher/awesome-mcp-servers',
        '动作': '用 API 检查 pulls 端点（列表 + 创建）',
        '结果': '整个 pulls 端点返回 404（连 PR 列表都取不到）→ 该仓库禁用了 PR 功能，不是我们的问题。改动仍在 fork 分支上。',
        '阻塞点': '仓库禁用 PR，只能等维护者手动合并或换列表',
        '下一步': '放弃该仓库（记录在案即可）',
    },
    {
        '时间': '2026-12-20 15:45',
        '目标站点': 'YuzeHao2023/Awesome-MCP-Servers（中文社区列表）',
        '动作': 'fork（实际名带 -1 后缀）→ 插入 Search & Web 段落底部 → git 推分支 → 建 PR',
        '结果': 'PR #1506 已创建 https://github.com/YuzeHao2023/Awesome-MCP-Servers/pull/1506 （+1/-0）',
        '阻塞点': '无',
        '下一步': '等审核；这条是中文社区列表，与我们的中文知识库匹配度最高',
    },
    {
        '时间': '2026-12-20 15:50',
        '目标站点': '（通用坑）GitHub PR head 校验',
        '动作': '排查 422 field:head invalid',
        '结果': 'GitHub 校验 head 时按「拥有者+分支名」在所有 fork 中查找；我们有两个 fork 带同名分支 add/obscure-knowledge-mcp（appcypher 的与 YuzeHao 的）→ 冲突。解法：每个仓库用独特分支名（如 add/obscure-knowledge-zh-cn），head 用简写 feng20100326:<branch>',
        '阻塞点': '已解决',
        '下一步': '提交其他列表时一律用独特分支名',
    },
    {
        '时间': '2026-12-20 15:00',
        '目标站点': '搜索引擎收录真相',
        '动作': '用 ego-lite 真实浏览器（真实 UA）访问百度搜索页',
        '结果': '脚本直连被反爬（1438 字节固定，"百度安全验证 网络不给力"）→ 之前报的「收录 0/3 引擎」是假指标；真实浏览器能过反爬（无验证码），但百度确实没收录我们（域名命中 0）。已把邮件指标改成「Agent 发现通道」清单',
        '阻塞点': '用户已明确放弃百度收录，不做百度侧提交',
        '下一步': '无',
    },
])

d['已突破'] = [
    'llmstxthub.com PR #3429（已创建，CodeRabbit 通过，等维护者合并）',
    'YuzeHao2023/Awesome-MCP-Servers PR #1506（已创建，中文社区列表）',
]
d['待办'] = ('① 官方 MCP Registry 发布（remote-only 需公网 HTTP 端点）'
              '② Glama：Altcha solver + email 注册 → 拿 Glama URL → 才能提 '
              'punkpeye/awesome-mcp-servers（99380 stars，强制 backlink）'
              '③ appcypher 已确认禁用 PR，放弃')
d['不可行'] = 'appcypher/awesome-mcp-servers（pulls 端点整体 404，仓库禁用 PR）'
d['工具脚本'].update({
    'tools/scan_awesome_lists.py': '批量探测各 awesome 列表：stars / PR端点可用性 / 是否强制Glama backlink',
    'tools/check_baidu_index.py': '诊断百度返回的是真结果页还是反爬页（移动版+桌面版 UA 对比）',
    'tools/create_yuzehao_pr.py': '创建 PR（head 用简写 + 独特分支名，避开多 fork 同名冲突）',
    'tools/submit_yuzehao_git.py': '在 YuzeHao 列表插入条目并推分支（已跑通）',
})

P.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
print('进展已记录，共', len(d['记录']), '条')
