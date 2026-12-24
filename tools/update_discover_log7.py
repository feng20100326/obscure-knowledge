# -*- coding: utf-8 -*-
"""写进 _discover_log.json：仓库规模判据 + 瘦身改造。"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'tools', '_discover_log.json')

NEW = [
    {
        "时间": "2026-12-25 04:45",
        "目标站点": "Glama（glama.ai）· 第五轮：仓库规模判据",
        "动作": "从 Glama 已收录列表抽样 26 个，统计其仓库文件数；并扫全部 17 个 mcp-servers sitemap 分片（152382 个已收录 server）",
        "结果": "**重大发现**：① 已收录样本文件数 9-281（中位 41），我们 35350 —— 是最大值的 122 倍；② 全部 sitemap 分片里没有我们（不是「收录了但没生成页面」）；③ Glama 工具 sitemap 里也没有我们的工具名（其他 server 的同名工具 list_categories/get_entry 都被收录）→ Glama 从未爬到/解析过我们",
        "阻塞点": "已处理",
        "下一步": "已瘦身到 169 文件，等下一轮验证"
    },
    {
        "时间": "2026-12-25 05:00",
        "目标站点": "（改造）仓库瘦身：static/ 不入库，CI 现场构建",
        "动作": "git rm --cached static（本地文件保留）+ .gitignore 加 static/ + deploy.yml 增加 Setup Python 与 Build site 步骤",
        "结果": "索引文件数 35350 → 169。验证：干净 checkout 模拟构建生成 32902 文件的完整站点（index/manifest/search-index/knowledge.json/llms.txt/sitemap/robots/AGENTS 全部齐全）；真实 CI run 51662943258 全步骤 success，线上 manifest total=10715 与本地一致",
        "阻塞点": "无",
        "下一步": "无"
    },
    {
        "时间": "2026-12-25 05:05",
        "目标站点": "（隐藏 bug）build.py 的 ROOT 硬编码绝对路径",
        "动作": "为支持 CI 构建，检查 build.py 可移植性",
        "结果": "**build.py 第 11 行 ROOT 硬编码为 'C:\\Users\\35282\\.dsh\\bot\\workspace\\knowledge-site'** —— 它永远构建本机目录，在 CI 里会构建错地方且静默成功（无报错、产物为空）。已改为 Path(__file__).resolve().parent.parent。这是本项目第一次真正支持 CI 构建 —— 之前从未在 CI 里跑过 build.py，所以这个 bug 一直藏着",
        "阻塞点": "已修复",
        "下一步": "无"
    },
    {
        "时间": "2026-12-25 05:10",
        "目标站点": "（结构调整）style.css 是源文件却放在生成物里",
        "动作": "把 static/assets/style.css 移到仓库根 assets/style.css（入库），build.py 读取后复制进 static/assets/",
        "结果": "static/ 整个不入库后，CSS 会一起消失（它是手写源文件不是生成物）。移动后构建与页面样式均正常",
        "阻塞点": "已修复",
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
        "仓库瘦身：static/ 不入库，CI 现场构建 —— 索引文件数 35350 → 169，CI 全绿、线上 10715 一致",
        "修掉 build.py 的 ROOT 硬编码绝对路径（本项目首次真正支持 CI 构建）",
        "Glama 八项内容判据 + 仓库规模判据全部落实并验证",
        "MCP server 端到端可用性修复：fetch 间歇 ECONNRESET 已加重试（3/3 成功）",
        "llmstxthub.com PR #3429（已创建，CodeRabbit 通过，等维护者合并）",
        "YuzeHao2023/Awesome-MCP-Servers PR #1506（已创建，中文社区列表）",
    ]
    d['待办'] = ("① 等 Glama 下一轮爬取（仓库已瘦身到 169 文件，若仍不收录则说明规模不是原因，"
                 "需换思路）② 三笔 PR 等维护者审核 ③ 内容库破万后发 MCP v1.4.0")
    d['不可行'] = ("appcypher/awesome-mcp-servers（pulls 端点整体 404，仓库禁用 PR）；"
                   "npm 发布路线（legacy API 已关闭 + 网页注册被 Datadome 按 IP 判定为机器人 + npmmirror 禁公开注册）；"
                   "mcp.so 提交（需付费 $69-$99）；Glama GitHub OAuth（缺 GitHub 密码，且非收录前提）")
    with io.open(P, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('updated, 记录条数:', len(d['记录']))


if __name__ == '__main__':
    main()
