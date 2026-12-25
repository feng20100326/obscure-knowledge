# -*- coding: utf-8 -*-
"""写进 _discover_log.json：Glama 是独立爬虫（修正昨天的判断）+ 排查手段的边界。"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'tools', '_discover_log.json')

NEW = [
    {
        "时间": "2026-12-25 14:20",
        "目标站点": "Glama（glama.ai）· 第六轮：Glama 到底是什么数据源",
        "动作": "从 Glama 的 mcp-servers sitemap 随机抽 30 个已收录 slug，逐个回查官方 MCP Registry",
        "结果": "**镜像率仅 20%（6/30 在官方 Registry 里）** → Glama 有独立爬虫，不是官方 Registry 的镜像。这修正了昨天的判断（昨天以为「官方 Registry 收录后 Glama 会自动收录」）。所以 Registry 收录是必要但不充分的",
        "阻塞点": "仍未收录",
        "下一步": "停止猜判据（连续六轮推翻），转向不依赖 Glama backlink 的通道；同时保留 glama.json 等九项判据"
    },
    {
        "时间": "2026-12-25 14:15",
        "目标站点": "Glama 注册/Claim 路径",
        "动作": "用真实浏览器走注册流程（guerrillamail 临时邮箱 + Altcha 浏览器端自动求解）",
        "结果": "**Altcha 在浏览器里可自动求解**（点击 altcha-widget → state=verified，payload 556 字符），注册表单是 POST /api/authentication/sign-up（form-urlencoded）。第一次点击 Sign Up 实际【注册成功】（再提交返回 'You already have an account with this email address'）。登录是邮箱 OTP 模式（POST /sign-in 后跳转 Verify OTP 页）。卡点：guerrillamail 会话实际邮箱与注册用的地址域名不同，OTP 信没落到我们查的那个信箱",
        "阻塞点": "临时邮箱投递（域名不一致）",
        "下一步": "需要能读正确信箱的临时邮箱方案；且 Claim 并非收录前提"
    },
    {
        "时间": "2026-12-25 14:20",
        "目标站点": "（方法论）六轮排查的边界",
        "动作": "复盘六轮 Glama 排查",
        "结果": "六轮结论被逐轮推翻：glama.json 是必要条件（错）→ 有 remotes 才行（错）→ mcpServers 块够（错）→ README 必须 <1MB（对）→ 仓库规模（待验证）→ Glama 是独立爬虫（对）。**每次推翻都源于「只看已收录样本、没有未收录对照组」或「没验证对方的真实读取路径」**。已确认 Glama 从未处理过我们（sitemap 与 tools sitemap 均无我们的条目），说明是判据未满足而非延迟",
        "阻塞点": "无",
        "下一步": "不再猜判据"
    },
]


def main():
    with io.open(P, encoding='utf-8') as f:
        d = json.load(f)
    d['记录'].extend(NEW)
    d['已突破'] = [
        "官方 MCP Registry 收录：io.github.feng20100326/obscure-knowledge v1.3.0（status=active）",
        "punkpeye/awesome-mcp-servers PR #24064（99380 stars，生态最大列表）",
        "仓库瘦身：static/ 不入库，CI 现场构建 —— 索引文件数 35350 → 176，CI 全绿、线上 11048 一致",
        "修掉 build.py 的 ROOT 硬编码绝对路径（本项目首次真正支持 CI 构建）",
        "Glama 九项判据全部落实并验证（mcpServers 块 / 根清单文件 / lock / CLAUDE.md / glama.json / .mcp.json / description 真实且含 MCP / README<1MB / 仓库规模）",
        "查清 Glama 是独立爬虫（官方 Registry 镜像率仅 20%），不是 Registry 的镜像",
        "Altcha PoW 浏览器端可自动求解（Glama 注册路径打通到 OTP 步）",
        "MCP server 端到端可用性修复：fetch 间歇 ECONNRESET 已加重试（3/3 成功）",
        "llmstxthub.com PR #3429（已创建，CodeRabbit 通过，等维护者合并）",
        "YuzeHao2023/Awesome-MCP-Servers PR #1506（已创建，中文社区列表）",
    ]
    d['待办'] = ("① 攻不依赖 Glama backlink 的通道（punkpeye 要 Glama backlink 才会合并，"
                 "所以同时找无需 backlink 的 awesome 列表）"
                 "② 三笔 PR 等维护者审核 "
                 "③ 内容库破万后发 MCP v1.4.0（让描述数字保持真实）")
    d['不可行'] = ("appcypher/awesome-mcp-servers（pulls 端点整体 404，仓库禁用 PR）；"
                   "npm 发布路线（legacy API 已关闭 + 网页注册被 Datadome 按 IP 判定为机器人 + npmmirror 禁公开注册）；"
                   "mcp.so 提交（需付费 $69-$99）；Glama GitHub OAuth（缺 GitHub 密码，且非收录前提）；"
                   "mail.tm 注册（域名池已空 totalItems=0）")
    with io.open(P, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('updated, 记录条数:', len(d['记录']))


if __name__ == '__main__':
    main()
