# -*- coding: utf-8 -*-
"""向交接手册追加第四十一~四十二章（Glama 第二判据 + MCP fetch 重试 + 对照组方法论）。"""
import io
import os

MANUAL = r'C:\Users\35282\.dsh\bot\workspace\运营CEO任务交接手册.md'

TEXT = r"""

## 第四十一章 Glama 收录的第二个判据：根目录必须有语言清单文件（2026-12-24 实测）

### 实证数据（这是判定依据，不是推测）

| 样本组 | 数量 | 根目录有语言清单文件（package.json / pyproject.toml / Cargo.toml / requirements.txt） |
|---|---|---|
| **已被 Glama 收录** | 16 | **16/16 有** |
| **未被 Glama 收录**（对照组） | 8 | **0/8 有** |
| 我们（12-24 修复前） | 1 | **无**（只在 `mcp/` 子目录里） |

### 结论

Glama 爬仓库时从**仓库根目录**读语言清单文件来判断编程语言、运行方式与安装命令。
清单放在子目录（如 `mcp/package.json`）它就看不到。

**修复**：仓库根目录加 `package.json`，用 workspaces 指向子包：
```json
{
  "name": "obscure-knowledge",
  "private": true,
  "workspaces": ["mcp"],
  "scripts": {
    "postinstall": "npm install --prefix mcp --no-package-lock",
    "start": "node mcp/server.mjs",
    "mcp": "node mcp/server.mjs"
  }
}
```
同时 README 安装命令从 `cd obscure-knowledge/mcp && npm install` 改成 `cd obscure-knowledge && npm install`。

**注意**：`.gitignore` 必须加 `node_modules/` 与 `package-lock.json`，否则依赖目录会被提交进仓库。

### Glama 收录判据汇总（三轮实测的完整结论）

| 判据 | 是否必需 | 证据 |
|---|---|---|
| README 里有 ```json 代码块，内容是 `mcpServers` 结构 | **是** | 4/4 命中 |
| 根目录有语言清单文件 | **是** | 16/16 命中，对照组 0/8 |
| `glama.json` | 否 | 第二批 4 个样本都没有它，但都被收录（它是 Claim 用的） |
| Dockerfile / LICENSE / npx / uvx 命令 | 否 | 各 1/4 或 3/4 |

## 第四十二章 MCP server 的 fetch 间歇失败（2026-12-24 修的真 bug）

### 现象

`tools/call` 约 **50% 概率**直接返回：
```
{"jsonrpc":"2.0","id":3,"error":{"code":-32603,"message":"fetch failed"}}
```
`initialize` 与 `tools/list` 正常（不走网络）。

### 根因

直连 GitHub Pages 时，前 1-2 次请求会以 ECONNRESET 失败：
```
cause: ECONNRESET Client network socket disconnected before secure TLS connection was established
```
之后连接被复用才正常（实测：第 0-1 次失败、第 2 次起 OK，耗时从 5s 降到 0.7s）。

**这不是本机特有** —— 任何 Agent 环境都会遇到，且第一次调用就失败会直接劝退用户与目录审核。

### 修复

`mcp/server.mjs` 加统一重试包装器（4 次指数退避，失败写 stderr）：
```js
async function fetchRetry(url, opts = {}, attempts = 4) {
  let lastErr
  for (let i = 0; i < attempts; i++) {
    try {
      const res = await fetch(url, opts)
      if (res.status >= 500 && i < attempts - 1) { /* 退避后重试 */ }
      return res
    } catch (e) {
      lastErr = e
      process.stderr.write(`[obscure] fetch 失败(${e?.cause?.code}), 第 ${i+1}/${attempts} 次重试: ${url}\n`)
      if (i < attempts - 1) await new Promise((r) => setTimeout(r, 800 * (i + 1)))
    }
  }
  throw lastErr
}
```
**所有** fetch 调用都要换成 `fetchRetry`（当前 3 处：`search-index.json`、`knowledge.json`、分片）。
⚠️ 批量替换时注意别把 helper 内部的 `await fetch(` 也换成 `fetchRetry`（会无限递归）。

### 回归测试（必做）

`tools/test_mcp_server.py`：用 stdio 起真实 server，跑 initialize → tools/list → tools/call，
验证返回真实条目内容。修复后 3/3 成功（修复前约 50%）。

**教训**：这类问题只有做端到端真实调用才会暴露 —— 只看"服务能启动"是不够的。

## 第四十三章 排查目录收录的方法论：必须设对照组（2026-12-24 总结）

连续两天判断错误，根因是同一个：**只看已收录样本的共同点，没有设未收录样本做对照组。**

| 时间 | 做法 | 结论 | 错在哪 |
|---|---|---|---|
| 12-22 | 抽样 4 个**已收录**仓库，找共同点 | 4/4 都有 `glama.json` → 断定它是必要条件 | 只有正样本，可能是巧合 |
| 12-23 | 换 4 个**新**已收录样本 | 4/4 都**没有** glama.json，但都被收录 → 推翻 | 仍只有正样本 |
| 12-24 | 16 个已收录 + **8 个未收录对照组** | 16/16 有根目录语言清单，对照组 0/8 → **真判据** | 加了对照组才定论 |

### 标准排查流程（以后照做）

1. 先读目录站**自己的机制说明**（Glama 的 Claim 弹层就明说了 "continuously fetch updates from GitHub"）
2. 抽 **≥12 个已收录样本**，统计特征命中率
3. 抽 **≥8 个未收录样本做对照组**，验证同一特征
4. **只在对照组上同样不命中**的特征才算必要条件
5. 逐个假设改完，用远端 raw 验证（目录爬的是 GitHub，不是本地）

### 配套脚本

- `tools/glama_status.py` —— 查 Glama 收录状态
- `tools/glama_root_manifest_test.py` —— 根目录清单命中率的对照实验
- `tools/glama_deep_compare.py` / `tools/glama_readme_parse.py` —— 特征对比与 README 解析
- `tools/check_remote_readme.py` / `tools/check_remote_root.py` —— 验证远端 raw 生效
"""


def main():
    with io.open(MANUAL, encoding='utf-8') as f:
        t = f.read()
    if '第四十一章 Glama 收录的第二个判据' in t:
        print('已存在，跳过')
        return
    t = t.rstrip() + '\n' + TEXT
    with io.open(MANUAL, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    print('已追加，总长度:', len(t))


if __name__ == '__main__':
    main()
