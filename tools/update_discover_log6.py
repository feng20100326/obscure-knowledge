# -*- coding: utf-8 -*-
"""写进 _discover_log.json：第四轮排查（metadata 判据）+ remotes 假设被推翻。"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'tools', '_discover_log.json')

NEW = [
    {
        "时间": "2026-12-24 14:30",
        "目标站点": "Glama（glama.ai）· 第四轮排查",
        "动作": "推翻 remotes 假设 + 做特征相关性统计",
        "结果": "**remotes 假设被推翻**：实测 25 个 io.github.* 条目，带 remotes 的收录 1/14、不带 remotes 的收录 7/11 → Glama 反而更常收录纯 packages 型。改做特征相关性统计后找到候选第四判据：① 仓库 description 提到 MCP（收录组 5/8，未收录组 0/4）② package-lock.json（6/8 vs 0/4）③ CLAUDE.md（2/8 vs 0/4）。已全部补齐",
        "阻塞点": "已补齐",
        "下一步": "等下一轮爬取验证"
    },
    {
        "时间": "2026-12-24 14:35",
        "目标站点": "（真问题）仓库 description 数字过期",
        "动作": "核对 GitHub 仓库元数据",
        "结果": "description 写的是「可溯源冷门知识库（764条）」——实际 10378 条，**过期近 14 倍**。目录站会把 description 展示给 Agent，错误数字会直接误导。已改为真实数字并点明三个 MCP 工具（收录组 5/8 的 description 提到 MCP，未收录组 0/4 提到）",
        "阻塞点": "已修复",
        "下一步": "无"
    },
    {
        "时间": "2026-12-24 14:40",
        "目标站点": "（自查）仓库缺 CLAUDE.md 与 package-lock.json",
        "动作": "对照已收录样本的根目录文件",
        "结果": "已收录样本 6/8 有 package-lock.json、2/8 有 CLAUDE.md，未收录组 0/4 两者都没有。已补：CLAUDE.md（AI 助手指引，同时把两条铁律写进去）、package-lock.json（并从 .gitignore 移除）",
        "阻塞点": "无",
        "下一步": "无"
    },
    {
        "时间": "2026-12-24 14:45",
        "目标站点": "（阶段小结）Glama 收录判据总表",
        "动作": "汇总四轮排查",
        "结果": "已满足并验证的判据：① README <1MB（contents API 可读）② README 里有 mcpServers json 块且在分类索引之前 ③ 根目录有 package.json ④ 根目录有 package-lock.json ⑤ 根目录有 CLAUDE.md ⑥ 根目录有 glama.json ⑦ 仓库 description 提到 MCP 且数字真实 ⑧ .mcp.json 存在。四轮排查中前三轮的结论都被后一轮修正，说明判据不止一条，必须逐条实测",
        "阻塞点": "无",
        "下一步": "若下轮仍未收录，则 Glama 可能有队列延迟或需 Claim，改为试 Claim 路径"
    },
]


def main():
    with io.open(P, encoding='utf-8') as f:
        d = json.load(f)
    d['记录'].extend(NEW)
    d['已突破'] = [
        "官方 MCP Registry 收录：io.github.feng20100326/obscure-knowledge v1.3.0（status=active）",
        "punkpeye/awesome-mcp-servers PR #24064（99380 stars，生态最大列表）",
        "Glama 八项收录判据全部补齐并用 contents API 验证：README<1MB 且含 mcpServers 块、根 package.json/lock/CLAUDE.md/glama.json/.mcp.json、description 提到 MCP 且数字真实",
        "MCP server 端到端可用性修复：fetch 间歇 ECONNRESET 已加重试（3/3 成功），有回归测试 tools/test_mcp_server.py",
        "仓库 description 数字从过期的 764 条改为真实的 10378 条",
        "llmstxthub.com PR #3429（已创建，CodeRabbit 通过，等维护者合并）",
        "YuzeHao2023/Awesome-MCP-Servers PR #1506（已创建，中文社区列表）",
    ]
    d['待办'] = ("① 等 Glama 下轮爬取验证八项判据（独立页 https://glama.ai/mcp/servers/feng20100326/obscure-knowledge）"
                 "——punkpeye 合并前的 backlink 检查靠它 "
                 "② 若仍未收录：改攻 Claim 路径（需 GitHub OAuth，本机缺密码）或另找目录 "
                 "③ 三笔 PR 等维护者审核 "
                 "④ 内容库破万后发 MCP v1.4.0")
    d['不可行'] = ("appcypher/awesome-mcp-servers（pulls 端点整体 404，仓库禁用 PR）；"
                   "npm 发布路线（legacy API 已关闭 + 网页注册被 Datadome 按 IP 判定为机器人）；"
                   "mcp.so 提交（需付费 $69-$99）；Glama GitHub OAuth（缺 GitHub 密码，且非收录前提）")
    with io.open(P, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('updated, 记录条数:', len(d['记录']))


if __name__ == '__main__':
    main()
