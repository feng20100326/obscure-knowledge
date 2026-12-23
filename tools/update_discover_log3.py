# -*- coding: utf-8 -*-
"""写进 _discover_log.json：修正 glama.json 结论 + 记录 README 被 build.py 覆盖这个真根因。"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'tools', '_discover_log.json')

NEW = [
    {
        "时间": "2026-12-23 14:30",
        "目标站点": "Glama（glama.ai）",
        "动作": "扩大样本重测收录判据（4 个新样本：knowledgeGraph / optcg-knowledge-mcp / ai-docs-mcp / crypto-knowledge）",
        "结果": "**修正昨天的结论**：这 4 个已收录样本的根目录【都没有 glama.json】——所以 glama.json 不是收录的必要条件。真正 4/4 共有的是：README 里有 ```json 代码块且内容是 mcpServers 结构（Glama 从这里解析安装配置与工具列表）+ 根目录有 package.json",
        "阻塞点": "已定位真根因",
        "下一步": "补 README 的 mcpServers 块（已在 build.py 固化并推送），等 Glama 下轮爬取"
    },
    {
        "时间": "2026-12-23 14:45",
        "目标站点": "（真根因）README 被 build.py 整体重写",
        "动作": "检查我们 README 为何没有 json 代码块",
        "结果": "build.py 用 readme = [...] 整体重写 README.md（1.5MB），我 12-22 手加的安装块当天就被 build 覆盖了。所以 12-22 推的 README 改动等于没推。修法：改 build.py 源码（与 SISTER_SITES / DIRECTORY_LINKS 同样的固化模式），并把安装块放在「分类索引」之前（位置 1223 vs 1967）",
        "阻塞点": "已修复",
        "下一步": "以后任何 README 内容改动都必须改 build.py，不能手改 README.md"
    },
    {
        "时间": "2026-12-23 14:50",
        "目标站点": "（教训）改产物不算修",
        "动作": "复盘 12-22 那次改动",
        "结果": "12-22 我手改 README 加 MCP 安装块、以为推送就生效了，实际当晚 build 就覆盖掉了 —— 白干一天。这与团队已有的教训一致（build.py 的 site_url 尾斜杠问题：改产物不算修，必须改源头）。今后 README/AGENTS.md/cite.html 等所有生成物，改动一律落在生成脚本里",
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
        "Glama 收录真根因已修：README 的 mcpServers 代码块固化进 build.py（远端 raw 验证位置 1223，合法 JSON）",
        "llmstxthub.com PR #3429（已创建，CodeRabbit 通过，等维护者合并）",
        "YuzeHao2023/Awesome-MCP-Servers PR #1506（已创建，中文社区列表）",
    ]
    d['待办'] = ("① 等 Glama 下轮爬取后确认独立页可访问"
                 "（https://glama.ai/mcp/servers/feng20100326/obscure-knowledge）——punkpeye 合并前的 backlink 检查靠它 "
                 "② 三笔 PR 等维护者审核 "
                 "③ 内容库破万后可发 MCP v1.4.0")
    d['不可行'] = ("appcypher/awesome-mcp-servers（pulls 端点整体 404，仓库禁用 PR）；"
                   "npm 发布路线（legacy API 已关闭 + 网页注册被 Datadome 按 IP 判定为机器人）；"
                   "mcp.so 提交（需付费 $69-$99）；Glama GitHub OAuth（缺 GitHub 密码，且非收录前提）")
    with io.open(P, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('updated, 记录条数:', len(d['记录']))


if __name__ == '__main__':
    main()
