# -*- coding: utf-8 -*-
"""把本轮突破写进 _discover_log.json。"""
import json
import os
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'tools', '_discover_log.json')

NEW = [
    {
        "时间": "2026-12-21 14:15",
        "目标站点": "官方 MCP Registry（registry.modelcontextprotocol.io）",
        "动作": "读官方文档 + Registry Go 源码确认校验规则；构建 MCPB 包；GitHub Actions OIDC 发布",
        "结果": "发布成功。io.github.feng20100326/obscure-knowledge v1.2.0，status=active，publishedAt=2026-12-21T06:13:51Z。查询端点：https://registry.modelcontextprotocol.io/v0.1/servers/io.github.feng20100326%2Fobscure-knowledge/versions/latest",
        "阻塞点": "已解除",
        "下一步": "Glama 会自动从官方 Registry 同步；同步后拿 Glama URL 补 punkpeye 的 backlink"
    },
    {
        "时间": "2026-12-21 14:20",
        "目标站点": "（通用坑）官方 Registry 发布认证",
        "动作": "试 gho_ OAuth token 换 Registry JWT",
        "结果": "被拒：401 \"This type of token is not accepted. Use a personal access token that starts with ghp_ or github_pat_\"。正解是 GitHub Actions OIDC（mcp-publisher login github-oidc），不需要 PAT 也不需要 npm 账号",
        "阻塞点": "无",
        "下一步": "无"
    },
    {
        "时间": "2026-12-21 14:25",
        "目标站点": "（通用坑）MCPB 包类型",
        "动作": "读 internal/validators/registries/mcpb.go 的服务端校验",
        "结果": "MCPB 只需：identifier 为 https 的 GitHub/GitLab release 下载 URL、路径形如 /owner/repo/releases/download/tag/file、URL 含 'mcp'、fileSha256 必填、HEAD 可达（200 或 302+Location 均可）。GitHub release 资产 302 到 S3 会被接受。不做包内容校验",
        "阻塞点": "无",
        "下一步": "无"
    },
    {
        "时间": "2026-12-21 14:40",
        "目标站点": "punkpeye/awesome-mcp-servers（99380 stars，生态最大列表）",
        "动作": "读 CONTRIBUTING → 插入 Search & Data Extraction 段落末尾 → 建 PR",
        "结果": "PR #24064 已创建 https://github.com/punkpeye/awesome-mcp-servers/pull/24064 （+1/-0，mergeable=true）",
        "阻塞点": "无",
        "下一步": "等维护者审核；合并前会检查 Glama backlink（已在仓库 README 加好）"
    },
    {
        "时间": "2026-12-21 14:45",
        "目标站点": "（通用坑）GitHub PR head invalid",
        "动作": "排查 422 field:head invalid",
        "结果": "根因不是分支名冲突，而是 fork 网络不对：feng20100326/awesome-mcp-servers 的 parent 是 appcypher/awesome-mcp-servers，不在 punkpeye 的 fork 网络里 → 跨网络不能提 PR。解法：新建 punkpeye 的专属 fork（feng20100326/awesome-mcp-servers-2）再提",
        "阻塞点": "已解决",
        "下一步": "无"
    },
    {
        "时间": "2026-12-21 14:50",
        "目标站点": "（通用坑）git push 到大仓库 fork",
        "动作": "git push 到 fork 反复 remote rejected / SSL EOF",
        "结果": "解法：改用 GitHub REST API（git blobs → trees → commits → refs）直接在 fork 上建分支，完全绕开 git 传输层",
        "阻塞点": "已解决",
        "下一步": "无"
    },
    {
        "时间": "2026-12-21 14:55",
        "目标站点": "Glama（glama.ai）",
        "动作": "查收录状态与 slug 规则",
        "结果": "官方 Registry 发布后 Glama 尚未同步（独立页 404，徽章 SVG 显示 'This MCP server is not listed on Glama'）。Glama 目录页标注 'Updated 2026-12-21 14:15'，按小时级同步。Glama 对 io.github.* 命名空间的 slug 用 owner/repo 短形式（不是 io.github.owner/repo）",
        "阻塞点": "等 Glama 下一次同步",
        "下一步": "同步后确认独立页可访问（https://glama.ai/mcp/servers/feng20100326/obscure-knowledge），punkpeye 合并前的 backlink 检查才会通过"
    },
]


def main():
    with open(P, encoding='utf-8') as f:
        d = json.load(f)
    d['记录'].extend(NEW)
    d['已突破'] = [
        "官方 MCP Registry 收录：io.github.feng20100326/obscure-knowledge v1.2.0（status=active）",
        "punkpeye/awesome-mcp-servers PR #24064（99380 stars，生态最大列表）",
        "llmstxthub.com PR #3429（已创建，CodeRabbit 通过，等维护者合并）",
        "YuzeHao2023/Awesome-MCP-Servers PR #1506（已创建，中文社区列表）",
    ]
    d['待办'] = ("① Glama 同步后确认独立页可访问（https://glama.ai/mcp/servers/feng20100326/obscure-knowledge）"
                 "——punkpeye 合并前会检查这个 backlink ② 三笔 PR 等维护者审核 "
                 "③ 后续版本发布：改 mcp/server.json 版本号 → 重建 MCPB → 发 Release → 打 tag 触发 OIDC 工作流")
    d['不可行'] = ("appcypher/awesome-mcp-servers（pulls 端点整体 404，仓库禁用 PR）；"
                   "npm 发布路线（npm 旧版 API 已关闭，只剩网页注册 + Datadome）")
    with open(P, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('updated, 记录条数:', len(d['记录']))
    print('已突破:', len(d['已突破']))


if __name__ == '__main__':
    main()
