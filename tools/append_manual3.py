# -*- coding: utf-8 -*-
"""补第三十八章：Glama 的 Claim 机制与收录机制原文证据。"""
import io
import os

MANUAL = r'C:\Users\35282\.dsh\bot\workspace\运营CEO任务交接手册.md'

TEXT = r"""

## 第三十八章 Glama 收录机制的原文证据（2026-12-23 用真实浏览器确认）

### Glama 自己的说法（Claim 弹层原文，2026-12-23 抓取）

> "You don't have to do anything for your server to appear on this site,
> **as we continuously fetch updates from GitHub.**
>
> However, there are advantages to claiming your MCP server page, and it's 100% free!
> - Update your server's description
> - Configure Docker build instructions
> - Receive notifications of reviews
>
> Sign in with GitHub so Glama can verify that you maintain this server."

**结论**：Glama 持续从 GitHub 抓取，**不需要手动提交**。Claim 只是可选的额外权益（改描述、配 Docker 指令、收 review 通知）。

Claim 需要 GitHub 登录（OAuth，scope 含 read:org），**本机只有 `gho_` token 没有 GitHub 密码 → 走不通**。
但 Claim 不是收录的前提，所以不影响我们。

### 收录判据的完整证据链（2026-12-23 逐条实测）

| 检验 | 结果 |
|---|---|
| 已收录仓库根目录是否都有 `glama.json` | **4/4 都有**（06ketan/medium-ops、06ketan/slideshot、00Para/noid-ai-wallet、007-cloud-star/metaworkbench-mcp） |
| `glama.json` 内容 | `{"$schema": "https://glama.ai/mcp/schemas/server.json", "maintainers": ["<github用户名>"]}` |
| 官方 schema | `https://glama.ai/mcp/schemas/server.json` → draft-07，required=["maintainers"]，maintainers 是 GitHub 用户名数组 |
| Glama 是否看官方 Registry | **不看**。middle-dot-network 在 Registry 里 packages 为空，却有 Glama 独立页 → 它自己爬 GitHub |
| 是否收录 mcpb 型 | **收录**（alchemyleads-seo/alchemyagent-claude-plugin 是 mcpb 且已收录） |
| 是否收录 packages-only（npm/pypi）型 | **收录**（5 样本中 3 个已收录） |
| slug 形式 | `owner/repo`（短形式）；`io.github.owner%2Frepo` 是 author 聚合页 |
| 目录页更新节奏 | 页面标注 `Updated <ISO时间戳>`，实测 **2026-12-22T20:43** → 小时级 |
| 收录页上的「Search MCP servers」输入框 | id/name 都没有，是自研的客户端配置 |

### 我们已做的（12-23 04:24 推送，已验证远端 raw HTTP 200）

- 仓库根目录 `glama.json`：`{"$schema": "https://glama.ai/mcp/schemas/server.json", "maintainers": ["feng20100326"]}`
- `mcp/package.json` 增加 `clients` 与 `mcpConfig` 字段（客户端配置，Glama 也会读）
- README 增加「MCP 服务器（让 Agent 直接检索并引用）」安装块（MCPB 包 + 通用客户端配置 + Registry 链接）

### 等待策略

Glama 目录页 `Updated` 时间戳就是它的爬取节奏锚点。**在 Updated 时间之后推送的仓库，要等下一轮**。
用 `tools/glama_status.py` 查状态：
- 独立页 404 / 徽章显示 "not listed on Glama" → 还没轮到，静默等待
- 独立页 200 且标题形如 "xxx by owner | Glama" → **已收录，立刻汇报**
"""


def main():
    with io.open(MANUAL, encoding='utf-8') as f:
        t = f.read()
    if '第三十八章 Glama 收录机制的原文证据' in t:
        print('已存在，跳过')
        return
    t = t.rstrip() + '\n' + TEXT
    with io.open(MANUAL, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    print('已追加，总长度:', len(t))


if __name__ == '__main__':
    main()
