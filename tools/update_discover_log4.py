# -*- coding: utf-8 -*-
"""写进 _discover_log.json：Glama 第二个判据（根目录语言清单）+ MCP fetch 间歇失败修复。"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'tools', '_discover_log.json')

NEW = [
    {
        "时间": "2026-12-24 04:20",
        "目标站点": "Glama（glama.ai）",
        "动作": "系统验证第二个收录判据：抽样 16 个已收录仓库 + 8 个未收录样本，比对根目录文件",
        "结果": "**16/16 已收录仓库的根目录都有语言清单文件**（package.json / pyproject.toml / Cargo.toml / requirements.txt），**8 个未收录样本全部没有**。我们仓库的语言清单只在 mcp/ 子目录、根目录没有 → 这是没被收录的第二个原因。已补根 package.json（workspaces=[mcp]，scripts 指向 mcp/server.mjs）",
        "阻塞点": "已解除",
        "下一步": "等 Glama 下轮爬取验证"
    },
    {
        "时间": "2026-12-24 04:25",
        "目标站点": "（真 bug）MCP server 工具调用随机失败",
        "动作": "写 tools/test_mcp_server.py 做端到端测试（stdio 起服务 + initialize + tools/list + tools/call）",
        "结果": "**发现真 bug**：tools/call 约 50% 概率报 'fetch failed'。根因：直连 GitHub Pages 时前 1-2 次请求 ECONNRESET（'Client network socket disconnected before secure TLS connection was established'），之后连接复用才正常。修复：所有 fetch 走 fetchRetry 包装器（4 次指数退避）。修复后 3/3 成功",
        "阻塞点": "已修复",
        "下一步": "无"
    },
    {
        "时间": "2026-12-24 04:30",
        "目标站点": "（方法论）目录收录的排查方法",
        "动作": "总结两天的 Glama 排查路径",
        "结果": "有效路径：① 先看目录站自己的机制（Glama Claim 弹层原文说 continuously fetch from GitHub）② 抽样已收录仓库做特征统计 ③ 用未收录样本做对照组 ④ 逐个假设验证。两次错误结论都是因为只看已收录样本的共同点而没有对照 —— 第一批 4 个样本全有 glama.json（但 glama.json 非必要），第二批才发现根目录语言清单 16/16 命中",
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
        "Glama 两个收录判据全部补齐：① README 的 mcpServers 代码块（固化进 build.py）② 根目录 package.json（16/16 命中率验证）",
        "MCP server 端到端可用性修复：fetch 间歇 ECONNRESET 已加重试（3/3 成功），并有 tools/test_mcp_server.py 回归测试",
        "llmstxthub.com PR #3429（已创建，CodeRabbit 通过，等维护者合并）",
        "YuzeHao2023/Awesome-MCP-Servers PR #1506（已创建，中文社区列表）",
    ]
    d['待办'] = ("① 等 Glama 下轮爬取确认两个判据是否生效（独立页 https://glama.ai/mcp/servers/feng20100326/obscure-knowledge）"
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
