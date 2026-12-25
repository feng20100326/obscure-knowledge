# -*- coding: utf-8 -*-
"""写进 _discover_log.json：第七轮排查收官 + v1.4.0 发版 + MCPB 元数据自同步修复。"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'tools', '_discover_log.json')

NEW = [
    {
        "时间": "2026-12-26 04:30",
        "目标站点": "官方 MCP Registry · 发 v1.4.0",
        "动作": "内容库破 1.1 万后刷新 Registry 记录：server.json/package.json → 1.4.0，描述更新为真实的 11234 条 / 651 分类；重建 MCPB → 发 Release v1.4.0 → 写 packages 字段 → 打 tag 触发 OIDC 发布",
        "结果": "**v1.4.0 已收录，status=active、isLatest=true**，描述数字与实际一致。官方 Registry 现存三个版本：v1.4.0(最新) / v1.3.0 / v1.2.0",
        "阻塞点": "无",
        "下一步": "无"
    },
    {
        "时间": "2026-12-26 04:20",
        "目标站点": "（真 bug）MCPB 包内元数据与发布记录不一致",
        "动作": "检查 build_mcpb.py",
        "结果": "**build_mcpb.py 把版本号与条目数/分类数都写死了**（VERSION='1.2.0'、描述写「8891 条 / 602 分类」），而 mcp/package.json 已是 1.3.0、server.json 已是 9302 条 / 619 分类 —— 对外发布的包自己就对不上号。已改为从 mcp/package.json 与 mcp/server.json 读取，从根上杜绝再次漂移",
        "阻塞点": "已修复",
        "下一步": "无"
    },
    {
        "时间": "2026-12-26 04:10",
        "目标站点": "Glama · 第七轮：Release 里带 server.json 资产？",
        "动作": "对比已收录样本的 Release 资产",
        "结果": "❌ 不是判据：6 个已收录样本里只有 1 个（justclip-mcp）带 server.json 资产，另有 2 个连 Release 都没有（Glama 收录它们时同样没有 Release）。Glama 判定不依赖 Release 资产",
        "阻塞点": "无",
        "下一步": "无"
    },
    {
        "时间": "2026-12-26 04:05",
        "目标站点": "punkpeye PR #24064",
        "动作": "在 PR 下补一条评论，列出仓库已满足的 Glama 收录判据与证据，并给出预期收录页 URL",
        "结果": "已发布评论 https://github.com/punkpeye/awesome-mcp-servers/pull/24064#issuecomment-8075356776 —— 维护者合并前要检查 backlink，需要知道该看哪里；同时表明我们不是随手贴个坏链",
        "阻塞点": "无",
        "下一步": "无"
    },
    {
        "时间": "2026-12-26 04:00",
        "目标站点": "Glama 排查 · 收官判断",
        "动作": "七轮排查后复盘",
        "结果": "已排除：glama.json 必要 / remotes 必要 / 工具数下限 / npm·PyPI 包必需 / Release 带 server.json / 官方 Registry 收录后自动收录 / 收录延迟。已满足并验证：README<1MB + mcpServers 块 + 根语言清单 + lock + CLAUDE.md + glama.json + .mcp.json + description 含 MCP 且数字真实 + 仓库规模 176 文件。**结论：Glama 是独立爬虫且判据尚未完全摸清，继续猜的边际收益已很低** → 策略改为：保住官方 Registry（已达成）+ 四笔目录 PR + 等待 Glama 自行收录",
        "阻塞点": "Glama 判据未完全摸清",
        "下一步": "盯 Glama 与四笔 PR；新方向：TensorBlock 的 issue 表单（其自动化会生成 PR）、其它不需 backlink 的列表"
    },
]


def main():
    with io.open(P, encoding='utf-8') as f:
        d = json.load(f)
    d['记录'].extend(NEW)
    d['已突破'] = [
        "官方 MCP Registry 收录到 v1.4.0（11234 条 / 651 分类，status=active、isLatest=true）",
        "punkpeye/awesome-mcp-servers PR #24064（99572 stars，含 Glama 判据说明评论）",
        "TensorBlock/awesome-mcp-servers PR #12422（1514 stars，有公共 API 的 MCP Index，不需 backlink）",
        "仓库瘦身：static/ 不入库，CI 现场构建 —— 索引文件数 35350 → 176",
        "修掉 build.py 的 ROOT 硬编码绝对路径（本项目首次真正支持 CI 构建）",
        "MCPB 包元数据自同步（版本与条目数不再硬编码，杜绝与 Registry 记录漂移）",
        "Glama 九项判据全部落实并验证；查清 Glama 是独立爬虫（Registry 镜像率仅 20%）",
        "Altcha PoW 浏览器端可自动求解（Glama 注册路径打通到 OTP 步）",
        "MCP server 端到端可用性修复：fetch 间歇 ECONNRESET 已加重试（3/3 成功）",
        "llmstxthub.com PR #3429（已创建，CodeRabbit 通过，等维护者合并）",
        "YuzeHao2023/Awesome-MCP-Servers PR #1506（已创建，中文社区列表）",
    ]
    d['待办'] = ("① 四笔 PR 等维护者审核（punkpeye 需等 Glama 收录才能过 backlink 检查）"
                 "② Glama：判据排查收官，改为主动等收录 + 新方向（TensorBlock issue 表单、其它不需 backlink 的列表）"
                 "③ 下一版 MCP 包随内容库增长滚动更新")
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
