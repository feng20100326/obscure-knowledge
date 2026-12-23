# -*- coding: utf-8 -*-
"""向交接手册追加第三十九~四十章（README 生成物覆盖 + Glama 收录真判据）。"""
import io
import os

MANUAL = r'C:\Users\35282\.dsh\bot\workspace\运营CEO任务交接手册.md'

TEXT = r"""

## 第三十九章 README.md 是生成物，手改必被覆盖（2026-12-23 白干一天后立的规矩）

**这是本项目最贵的坑之一**，务必记住。

### 事实

`tools/build.py` 用 `readme = [...]` **整体重写** `README.md`（当前约 1.5MB，含全部分类索引）。
凡是不在 build.py 里固化的 README 内容，**每次 build 都会被抹掉**。

build.py 里已有三处固化先例，照着做即可：
- `SISTER_SITES` —— 姊妹站链接区块
- `DIRECTORY_LINKS` —— 目录收录区块（llms.txt hub / 官方 Registry / Glama）
- `AGENTS_MD` —— AGENTS.md 全文

### 12-23 的实际翻车经过

12-22 我用 `tools/add_mcp_install_docs.py` **手改 README.md** 加了 MCP 安装块，commit + push，看起来成功。
12-23 凌晨 build 跑完 → **那块内容当天就没了**。
于是 Glama 爬仓库时看不到任何安装配置 → 收录不了 → 以为是「同步还没到」，白等了一天。

**这跟团队已有的教训完全一致**（build.py 的 `site_url()` 尾斜杠问题：改产物不算修，必须改源头）。

### 铁律

> **README.md / AGENTS.md / cite.html / llms.txt / api/*.json 等一切由 build.py 生成的文件，
> 改动一律落在生成脚本里，绝不手改产物。**

自查方法：`grep -n "readme" tools/build.py` 看这段逻辑，
把新内容加进对应的列表常量，然后重跑 `python tools\build.py` 验证。

### 配套检查脚本

`tools/check_readme_mcp_block.py` —— 验证 README 里的 json 代码块是否存在、是否合法 JSON、
是否含 `mcpServers`、位置是否在「分类索引」之前。
`tools/check_remote_readme.py` —— 同样的检查，但读 **GitHub raw**（目录爬的是远端，不是本地）。

## 第四十章 Glama 收录的真实判据（2026-12-23 两轮实测，修正了前一天的错误结论）

### 前一天的结论（部分错误，已修正）

12-22 我抽样 4 个已收录仓库，发现 4/4 根目录都有 `glama.json`，判断它是收录信号。
12-23 换 4 个新样本重测 → **这 4 个都没有 `glama.json`，但都被收录了**。
→ `glama.json` **不是**收录的必要条件（它只是"认领维护权"的声明文件，Claim 用）。

### 真正的共同点（4/4 全部命中）

| 特征 | 命中 | 说明 |
|---|---|---|
| **README 里有 ```json 代码块，内容是 `mcpServers` 结构** | **4/4** | **Glama 从这里解析安装配置与工具列表** |
| 根目录有 `package.json` / `pyproject.toml` / `Cargo.toml` | 4/4 | 判断编程语言与运行方式 |
| README 有安装说明（Install 段或 npx/uvx 命令） | 4/4 | |
| `glama.json` | 0/4（第一批样本 4/4） | **非必要** |
| Dockerfile | 1/4 | 非必要 |
| LICENSE | 3/4 | 非必要 |
| npx / uvx 命令 | 各 1/4 | 非必要 |

样本原文（ChenLiangChong/knowledgeGraph）：
```markdown
### MCP Configuration
In your project's `.mcp.json`:
```json
{
  "mcpServers": {
    "knowledge-graph": {
      "command": "node",
      "args": ["/absolute/path/to/mcp/knowledge-graph/main.js"]
    }
  }
}
```
```

### 我们的修复（已推送并验证）

`tools/build.py` 里固化生成 MCP 安装块，含：
- 安装步骤（git clone + npm install）
- **一个合法的 ```json mcpServers 代码块**（这是关键）
- Claude Desktop / Claude Code 用法
- MCPB 包下载说明
- 官方 Registry 收录声明

**位置很重要**：必须排在「分类索引」（1.5MB）之前，否则解析器读不到。
实测远端 README：MCP 段起点 934，json 块位置 1223，分类索引起点 1967。

验证：`python tools\check_readme_mcp_block.py`（本地）、`python tools\check_remote_readme.py`（远端 raw）。

### Glama 收录机制的其它已验证事实

- **Glama 不看官方 Registry 记录，自己爬 GitHub 仓库**
  （证据：middle-dot-network 在 Registry 里 packages 为空，却有 Glama 独立页）
- 收录 npm/pypi 型 ✅、mcpb 型 ✅、remote 型 ✅、纯 stdio 型 ✅
- slug 用 `owner/repo` 短形式：`https://glama.ai/mcp/servers/feng20100326/obscure-knowledge`
- Glama 自己的原话（Claim 弹层）：
  "You don't have to do anything for your server to appear on this site,
  as we continuously fetch updates from GitHub."
- 目录页标注 `Updated <ISO时间戳>`，实测小时级
- Claim 弹层也确认：**不需要手动提交**，Claim 只是可选权益（改描述、配 Docker 指令、收 review 通知）
- Claim 需要 GitHub OAuth（scope 含 read:org），本机只有 `gho_` token 没有密码 → 走不通，
  **但 Claim 不是收录前提，不影响**
"""


def main():
    with io.open(MANUAL, encoding='utf-8') as f:
        t = f.read()
    if '第三十九章 README.md 是生成物' in t:
        print('已存在，跳过')
        return
    t = t.rstrip() + '\n' + TEXT
    with io.open(MANUAL, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    print('已追加，总长度:', len(t))


if __name__ == '__main__':
    main()
