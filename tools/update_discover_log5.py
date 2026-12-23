# -*- coding: utf-8 -*-
"""写进 _discover_log.json：README 1MB 限制这个真正的拦路虎。"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'tools', '_discover_log.json')

NEW = [
    {
        "时间": "2026-12-24 05:00",
        "目标站点": "Glama（glama.ai）",
        "动作": "第三次排查：查 GitHub contents API 对不同大小 README 的返回",
        "结果": "**找到真正的拦路虎（第三个判据）**：GitHub contents API 对超过 1MB 的文件返回 content=\"\" 且 encoding=\"none\" —— 目录站读 README 时什么也拿不到。我们的 README 因含全部分类索引涨到 2.64MB；而已收录样本只有 8-22KB。修复：分类索引设 900KB 预算，完整索引移到 CATEGORY_INDEX.md。验证：远端 README 现在 encoding=base64、content 正常返回、含 mcpServers=True，与已收录样本完全一致",
        "阻塞点": "已解除",
        "下一步": "等 Glama 下轮爬取 —— 三个判据现在全部满足（README mcpServers 块 + 根目录 package.json + README <1MB）"
    },
    {
        "时间": "2026-12-24 05:05",
        "目标站点": "（方法论补充）为什么前两轮修复都没用",
        "动作": "复盘 12-23 与 12-24 早上的两次修复为何无效",
        "结果": "因为两次修复都写在 README 里，而目录站根本读不到这个文件（超过 1MB）。**修之前必须先确认对方「能看到什么」** —— 用对方的读取方式（contents API）验证，而不是用自己机器上的 raw 读取。教训：验证要和对方的读取路径一致",
        "阻塞点": "无",
        "下一步": "无"
    },
]


def main():
    with io.open(P, encoding='utf-8') as f:
        d = json.load(f)
    d['记录'].extend(NEW)
    d['已突破'] = [
        "官方 MCP Registry 收录：io.github.feng20100326/obscure-knowledge v1.3.0（status=active）",
        "punkpeye/awesome-mcp-servers PR #24064（99380 stars，生态最大列表）",
        "Glama 三个收录判据全部满足并已验证：① README 的 mcpServers 代码块 ② 根目录 package.json ③ README <1MB（contents API 可读，已验证 content 正常返回）",
        "MCP server 端到端可用性修复：fetch 间歇 ECONNRESET 已加重试（3/3 成功），有回归测试 tools/test_mcp_server.py",
        "llmstxthub.com PR #3429（已创建，CodeRabbit 通过，等维护者合并）",
        "YuzeHao2023/Awesome-MCP-Servers PR #1506（已创建，中文社区列表）",
    ]
    d['待办'] = ("① 等 Glama 下轮爬取确认三个判据生效（独立页 https://glama.ai/mcp/servers/feng20100326/obscure-knowledge）"
                 "——punkpeye 合并前的 backlink 检查靠它 "
                 "② 三笔 PR 等维护者审核 "
                 "③ 内容库破万后发 MCP v1.4.0")
    d['不可行'] = ("appcypher/awesome-mcp-servers（pulls 端点整体 404，仓库禁用 PR）；"
                   "npm 发布路线（legacy API 已关闭 + 网页注册被 Datadome 按 IP 判定为机器人）；"
                   "mcp.so 提交（需付费 $69-$99）；Glama GitHub OAuth（缺 GitHub 密码，且非收录前提）")
    with io.open(P, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('updated, 记录条数:', len(d['记录']))


if __name__ == '__main__':
    main()
