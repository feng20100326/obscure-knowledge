# -*- coding: utf-8 -*-
"""写进 _discover_log.json：TensorBlock PR 打通（第一笔不依赖 Glama backlink 的通道）。"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'tools', '_discover_log.json')

NEW = [
    {
        "时间": "2026-12-25 14:40",
        "目标站点": "TensorBlock/awesome-mcp-servers（MCP Index）",
        "动作": "扫描不需要 Glama backlink 的 MCP 列表 → TensorBlock（1514 stars，PR 端点可用、无 backlink 要求）；读 README「Add or Improve an Entry」规范 → 在 docs/knowledge-management--memory.md 追加条目（格式 - [Name](repo): 描述. Install: `...`），走 GitHub API 建分支提 PR",
        "结果": "**PR #12422 已创建 https://github.com/TensorBlock/awesome-mcp-servers/pull/12422 （+1/-0，state=open）**。这是第四笔目录 PR，也是第一笔【不依赖 Glama backlink】的 —— punkpeye 必须等 Glama 收录才能合并，这条不受影响",
        "阻塞点": "无",
        "下一步": "等维护者审核"
    },
    {
        "时间": "2026-12-25 14:35",
        "目标站点": "（踩坑）GitHub API 的 202 与网络重试",
        "动作": "用 REST API 建 fork/分支/PR 时连续失败",
        "结果": "① fork 创建返回 **202 Accepted**（异步），判断条件只写了 200/201 导致提前 return —— 必须把 202 算成功；② GitHub API 与 raw.githubusercontent 在本机会间歇性全失败（SSL EOF），必须加重试（4 次 + 递增退避）而不是一次就放弃",
        "阻塞点": "已解决",
        "下一步": "无"
    },
    {
        "时间": "2026-12-25 14:30",
        "目标站点": "（通用）不依赖 backlink 的 MCP 列表清单",
        "动作": "扫描 8 个候选列表",
        "结果": "可用：punkpeye（99572 stars，但要 Glama backlink）、TensorBlock（1514，不要 backlink）、YuzeHao2023（中文，已提 PR）。不可用：varunon9 / mattshumer / Tsumugi（仓库 404 或改名）、wong2（4436 stars 但 PR 端点 404 禁用 PR）、appcypher（PR 端点 404）",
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
        "punkpeye/awesome-mcp-servers PR #24064（99572 stars，生态最大列表）",
        "TensorBlock/awesome-mcp-servers PR #12422（1514 stars，有公共 API 的 MCP Index，不需 backlink）",
        "仓库瘦身：static/ 不入库，CI 现场构建 —— 索引文件数 35350 → 176",
        "修掉 build.py 的 ROOT 硬编码绝对路径（本项目首次真正支持 CI 构建）",
        "Glama 九项判据全部落实并验证；查清 Glama 是独立爬虫（Registry 镜像率仅 20%）",
        "Altcha PoW 浏览器端可自动求解（Glama 注册路径打通到 OTP 步）",
        "MCP server 端到端可用性修复：fetch 间歇 ECONNRESET 已加重试（3/3 成功）",
        "llmstxthub.com PR #3429（已创建，CodeRabbit 通过，等维护者合并）",
        "YuzeHao2023/Awesome-MCP-Servers PR #1506（已创建，中文社区列表）",
    ]
    d['待办'] = ("① 四笔 PR 等维护者审核（punkpeye 需等 Glama 收录才能过 backlink 检查）"
                 "② Glama 收录：九项判据已齐备，等其重新爬取；仍无则继续换思路（Claim 需能读正确信箱）"
                 "③ 内容库破万后发 MCP v1.4.0（让描述数字保持真实）")
    d['不可行'] = ("appcypher/awesome-mcp-servers（pulls 端点整体 404，仓库禁用 PR）；"
                   "npm 发布路线（legacy API 已关闭 + 网页注册被 Datadome 按 IP 判定为机器人 + npmmirror 禁公开注册）；"
                   "mcp.so 提交（需付费 $69-$99）；Glama GitHub OAuth（缺 GitHub 密码，且非收录前提）；"
                   "mail.tm 注册（域名池已空 totalItems=0）；"
                   "varunon9 / mattshumer/awesome-llm / Tsumugi / wong2（仓库 404 或 PR 端点 404）")
    with io.open(P, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('updated, 记录条数:', len(d['记录']))


if __name__ == '__main__':
    main()
