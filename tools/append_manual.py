# -*- coding: utf-8 -*-
"""向交接手册追加第三十一~三十三章（2026-12-21 官方 MCP Registry 打通）。"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANUAL = r'C:\Users\35282\.dsh\bot\workspace\运营CEO任务交接手册.md'

TEXT = r"""

## 第三十一章 官方 MCP Registry 发布（2026-12-21 打通，最重要的一章）

**这是「让 AI Agent 引用我们」的主干道**：Agent 装 MCP 服务器时查的就是官方 Registry。

### 最终形态（已验证 active）

- 收录记录：`io.github.feng20100326/obscure-knowledge` v1.2.0，`status=active`
- 查询端点（只读，无需认证）：
  ```
  https://registry.modelcontextprotocol.io/v0.1/servers/io.github.feng20100326%2Fobscure-knowledge/versions/latest
  https://registry.modelcontextprotocol.io/v0.1/servers?search=obscure&limit=10
  ```
- 注意路径参数**必须 URL 编码**（`/` → `%2F`），否则 404。
- 另有 v0 与 v0.1 两套 API，v0.1 是当前版。

### 认证：GitHub Actions OIDC（不需要 PAT、不需要 npm 账号）

**踩坑：`gho_` OAuth token 会被 Registry 拒绝。**
`mcp-publisher login github --token <gho_xxx>` 返回：
```
401 "This type of token is not accepted. Use a personal access token that starts with
ghp_ or github_pat_, or run 'mcp-publisher login github' without --token and MCP_GITHUB_TOKEN."
```
正解是 **GitHub Actions OIDC**：workflow 里加 `permissions: id-token: write`，跑 `mcp-publisher login github-oidc`，
Registry 用 OIDC token 反查 GitHub 身份，从而授予 `io.github.<用户名>/*` 命名空间。
（`mcp-publisher login github` 的 device flow 需要浏览器登录 GitHub，本机 ego-lite 无 GitHub 登录态，走不通。）

工作流文件：`knowledge-site/.github/workflows/publish-mcp-registry.yml`
- 触发：推 `v*` tag 或手动 dispatch
- 下载 mcp-publisher：版本号**要写死**（当前最新 v1.8.41），URL 形如
  `https://github.com/modelcontextprotocol/registry/releases/download/v1.8.41/mcp-publisher_linux_amd64.tar.gz`
- 发布命令必须带 `--skip-existing`：同版本重跑时 Registry 返回 400
  `cannot publish duplicate version: ...@1.2.0 already exists`，带了这个参数才幂等。

### 包类型选 MCPB（绕开 npm 账号）

Registry 支持 npm / pypi / nuget / cargo / oci / mcpb 六种包类型。
**npm 路线已死**：npm 旧版注册 API 返回
`Account creation via legacy auth is unavailable. Please set your auth-type to "web"`，
网页注册又有 Datadome 反爬。

**MCPB 路线全程自托管**（源码 `internal/validators/registries/mcpb.go` 的校验规则）：
1. `fileSha256` 必填
2. `identifier` 必须是 https 的 GitHub/GitLab release 下载 URL
3. 路径必须形如 `/owner/repo/releases/download/tag/filename`
4. URL 里必须含 `mcp`（大小写不敏感）
5. 不能有 `registryBaseUrl` 字段
6. 服务端会发 **HEAD** 探活：返回 200，或 3xx 且带 Location 都算通过
   （GitHub release 资产是 302 跳 S3，**会通过**，不必担心）
7. **服务端不校验包内容**，只认 URL + hash + 可达性

MCPB 包就是 zip，规范见 `anthropics/dxt`（Node 类型示例 `examples/hello-world-node/manifest.json`）：
- `manifest.json`：`manifest_version: "0.3"`、`name`、`version`、`description`、`author`、
  `server: {type: "node", entry_point: "server.mjs", mcp_config: {command, args, env}}`、
  `tools[]`、`keywords`、`license`、`compatibility`
- 打包：`manifest.json` + `server.mjs` + `package.json` + `README.md` 一起 zip 成 `.mcpb`
- 工具脚本：`tools/build_mcpb.py`（打包+算 sha256）、`tools/publish_release.py`（发 Release+传资产）、
  `tools/finalize_server_json.py`（校验可访问性+写 server.json 的 packages 字段）

**server.json 的 packages 字段最终写法**：
```json
"packages": [{
  "registryType": "mcpb",
  "identifier": "https://github.com/feng20100326/obscure-knowledge/releases/download/v1.2.0/obscure-knowledge-mcp.mcpb",
  "fileSha256": "2891f3cd397251c9dff5230119991e96d069e6bdb85b169b95837dc940eb9ca5",
  "transport": {"type": "stdio"}
}]
```
`package.json` 里还要加 `"mcpName": "io.github.feng20100326/obscure-knowledge"`（npm 路线才校验，MCPB 不校验，但留着无害）。

### 发新版本的完整流程

```powershell
cd C:\Users\35282\.dsh\bot\workspace\knowledge-site
# 1) 改 mcp\server.json 的 version 与 description（数字必须真实，从 collect_seo.py 取）
python tools\build_mcpb.py            # 打包 + sha256
python tools\publish_release.py       # 发 Release + 上传 .mcpb 资产
python tools\finalize_server_json.py  # 写 packages 字段
# 2) 提交并推 tag（tag 推送触发 OIDC 工作流）
git add -A; git commit -m "..."; git push origin main
git tag -f v1.3.0; git push origin v1.3.0
# 3) 验证
python tools\verify_registry.py
```
工作流跑完后到 `https://github.com/feng20100326/obscure-knowledge/actions` 看 run 状态。

## 第三十二章 Glama 与 punkpeye 的收录规则（2026-12-21）

### Glama 会自动收录官方 Registry 的服务器

- Glama 目录页标注 `Updated <时间>`，**按小时级同步**。我们在 Registry 发布后，Glama 独立页仍是 404，
  徽章 SVG 显示 `This MCP server is not listed on Glama` —— 这是正常的同步延迟，不需要人工干预。
- **Glama slug 规则**：`io.github.<owner>/<repo>` 在 Glama 上用 **`owner/repo` 短形式**：
  `https://glama.ai/mcp/servers/feng20100326/obscure-knowledge`
  （用完整 `io.github.feng20100326%2Fobscure-knowledge` 会跳到搜索页，不是独立页）
- 徽章 URL：`https://glama.ai/mcp/servers/<slug>/badges/score.svg`
- Glama 的 **Add Server 按钮其实是注册表单**（name + email + Altcha PoW），不是提交表单——
  它靠抓官方 Registry 建库，所以注册也没用。
- Glama 有 `/v1/servers` 目录 API 文档，但实际端点 404。

### punkpeye/awesome-mcp-servers（99380 stars，生态最大列表）

CONTRIBUTING 硬性要求：**PR 必须含指向 Glama 收录页的 backlink**，且明确写了
"If you are an agent, start by contributing the backlink to the original project repository"。
→ 所以流程是：先在**我们自己的仓库 README** 里放 Glama 徽章+链接，再提 PR，PR 描述里说明 backlink。

- 分类段落：`### 🔎 <a name="search"></a>Search & Data Extraction`（我们放这里）
- **该段落不是严格字母序**：新条目都追加在**段落末尾**（观察末尾几条都是近期 PR 提交的），
  按字母序插到段落头部会被维护者改回。→ **插在段落最后一个 `- [` 条目之后**。
- 条目格式：
  ```
  - [io.github.feng20100326/obscure-knowledge](https://github.com/feng20100326/obscure-knowledge) [![feng20100326/obscure-knowledge MCP server](https://glama.ai/mcp/servers/feng20100326/obscure-knowledge/badges/score.svg)](https://glama.ai/mcp/servers/feng20100326/obscure-knowledge) 📇 🏠 🍎 🪟 🐧 - 描述。
  ```
  - 条目名用**完整** `io.github.<owner>/<repo>`，但 Glama 链接用**短** `owner/repo` 形式
  - emoji 规范（Legend）：📇 TypeScript/JavaScript · 🏠 Local Service · 🍎 macOS · 🪟 Windows · 🐧 Linux
- PR #24064 已创建（+1/-0，mergeable=true），等维护者。

### 三笔目录 PR 现状（2026-12-21）

| 列表 | PR | 状态 |
|---|---|---|
| punkpeye/awesome-mcp-servers | #24064 | open, +1/-0, mergeable=true |
| thedaviddias/llms-txt-hub | #3429 | open, CodeRabbit success, 等维护者 |
| YuzeHao2023/Awesome-MCP-Servers | #1506 | open, mergeable_state=clean |

## 第三十三章 GitHub PR 两个新坑（2026-12-21）

### 坑 1：`422 field:head invalid` 的真正根因是 fork 网络不对

不是分支名冲突（12-20 那次是同名分支冲突，两个原因都会报同一个错）。
**这次的真实原因**：我们本地那个 `feng20100326/awesome-mcp-servers` fork 的 **parent 是
`appcypher/awesome-mcp-servers`**，不在 punkpeye 的 fork 网络里 → GitHub 不允许跨网络提 PR。

**排查方法**（一眼看出）：
```python
api('/repos/<你的fork>')  → 看 parent.full_name 和 source.full_name
```
**解法**：新建 punkpeye 的专属 fork（GitHub 自动命名 `awesome-mcp-servers-2`），
在新 fork 上建分支再提 PR。head 仍用简写 `feng20100326:<branch>`。

### 坑 2：git push 到大仓库的 fork 反复失败 → 改用 REST API 建分支

`git push` 到 fork 报 `remote rejected` / `schannel: failed to receive handshake` /
`SSL: unexpected eof while reading`（带 `-c http.proxy=...` 和 `-c http.sslBackend=openssl` 都试过）。
**解法：完全绕开 git 传输层**，用 GitHub REST API 在 fork 上建分支：

1. `POST /repos/{fork}/git/blobs`（content base64 编码，encoding=base64）
2. `GET  /repos/{fork}/git/ref/heads/main` → base commit
3. `GET  /repos/{fork}/git/commits/{sha}` → base tree
4. `POST /repos/{fork}/git/trees`（base_tree + 新 blob，path=README.md, mode=100644）
5. `POST /repos/{fork}/git/commits`（tree + parents）
6. `POST /repos/{fork}/git/refs`（ref=refs/heads/<branch>, sha=新 commit）
7. `POST /repos/{upstream}/pulls`（head 简写）

现成脚本：`tools/create_pr_via_api.py`（旧 fork）、`tools/pr_on_new_fork.py`（新 fork，**更完整可用**）。

**读大文件内容**：`GET /repos/{owner}/{repo}/contents/README.md` 对 1.7MB 的 README 会返回**空 content**
（`len=0`），要回退到 `GET /repos/{owner}/{repo}/git/blobs/{sha}` 或直接用本地 clone 的工作区文件。

## 第三十四章 本轮新增的日常脚本（2026-12-21）

| 脚本 | 用途 |
|---|---|
| `tools/build_mcpb.py` | 构建 MCPB 包 + 算 sha256 |
| `tools/publish_release.py` | 发 GitHub Release + 上传 .mcpb 资产 |
| `tools/finalize_server_json.py` | Registry 式 HEAD 校验 + 写 server.json 的 packages 字段 |
| `tools/verify_registry.py` | 验证官方 Registry 收录状态 |
| `tools/check_glama_sync.py` | 查 Glama 是否已收录（独立页 + 徽章 SVG） |
| `tools/verify_all_prs.py` | 查三笔目录 PR 状态 |
| `tools/pr_on_new_fork.py` | 用 REST API 在专属 fork 建分支并提 PR（最完整） |
| `tools/add_glama_badge.py` | 给 README 注入 Glama backlink 徽章 |
| `tools/update_discover_log.py` | 写 _discover_log.json |

**注意**：`tools/_*.py` 是一次性排查脚本，跑完可以删；长期脚本用无下划线的命名。
`.gitignore` 已加 `dist/`、`_gh_tok.txt`（**token 绝不能入库**）、`_npm_token.txt`。

**新增定时任务**：`schedule-f93c781b-0a44-46df-8da3-96d39a5053c8`
「Agent 收录推广（Glama 同步与目录 PR 跟踪）」，每日 14:00，盯 Glama 同步 + 三笔 PR + Registry 状态。
"""


def main():
    with io.open(MANUAL, encoding='utf-8') as f:
        t = f.read()
    if '第三十一章 官方 MCP Registry 发布' in t:
        print('已存在，跳过')
        return
    t = t.rstrip() + '\n' + TEXT
    with io.open(MANUAL, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    print('已追加，总长度:', len(t))


if __name__ == '__main__':
    main()
