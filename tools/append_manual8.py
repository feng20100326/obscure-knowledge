# -*- coding: utf-8 -*-
"""向交接手册追加第四十六~四十七章（仓库规模判据 + CI 构建改造与 build.py 路径坑）。"""
import io
import os

MANUAL = r'C:\Users\35282\.dsh\bot\workspace\运营CEO任务交接手册.md'

TEXT = r"""

## 第四十六章 仓库规模可能是目录站收录的隐藏判据（2026-12-25）

### 实测数据

从 Glama 已收录列表里抽样 26 个仓库，统计文件数：

| 组别 | 文件数范围 | 样本量 |
|---|---|---|
| **已被 Glama 收录** | **9 ~ 281**（中位 41） | 26 |
| 未收录样本 | 174 | 1（该样本缺 mcpServers 块，属另一原因） |
| **我们（改造前）** | **35350** | 1 |

**我们是已收录样本最大值的 125 倍。**

### 两条独立证据表明 Glama 从未处理过我们

1. 扫完 Glama 全部 17 个 `mcp-servers` sitemap 分片（**152382 个已收录 server**），
   没有我们 → 不是「收录了但页面没生成」
2. 扫完 8 个 `mcp-tools` sitemap 分片（**30049 个工具 url**），
   其他 server 的**同名工具**（`list_categories` / `get_entry` / `search_knowledge`）
   都被收录，我们的没有 → Glama 从未解析出我们的工具

### 改造：static/ 不入库，CI 现场构建

`static/` 每个条目三个文件（html + json + md），一万多条就是 3.5 万文件。

```powershell
git rm -r --cached static      # 只从索引移除，本地文件保留
# .gitignore 加 static/
```

`deploy.yml` 增加两步：
```yaml
- name: Setup Python
  uses: actions/setup-python@v5
  with: { python-version: "3.12" }
- name: Build site
  run: python tools/build.py
```

**效果**：索引文件数 35350 → **169**。
**验证**：① 干净 checkout 模拟构建 → 生成 32902 文件完整站点；
② 真实 CI run 全步骤 success；③ 线上 `api/manifest.json` total=10715 与本地一致。

### 附带修掉两个隐藏 bug

**bug 1：build.py 的 ROOT 硬编码绝对路径**（第 11 行）
```python
# 改前
ROOT = Path(r'C:\Users\35282\.dsh\bot\workspace\knowledge-site')
# 改后
ROOT = Path(__file__).resolve().parent.parent
```
这个 bug 一直藏着 —— **本项目此前从未在 CI 里跑过 build.py**，
所以它在 CI 里会构建本机目录、静默成功（无报错、产物为空）。
这是「改造之后才发现」的典型：不做 CI 构建就永远不会暴露。

**bug 2：style.css 是手写源文件却放在生成物里**
`static/assets/style.css` 是手写的，但 static/ 整个不入库后它会消失。
→ 移到仓库根 `assets/style.css`（入库），build.py 读它并复制进 `static/assets/`：

```python
CSS_SRC = ROOT / 'assets' / 'style.css'
(STATIC / 'assets').mkdir(parents=True, exist_ok=True)
if CSS_SRC.exists():
    shutil.copyfile(CSS_SRC, STATIC / 'assets' / 'style.css')
```

### 教训

1. **目录站的收录判据可能包含仓库规模** —— 内容再全，仓库太大也可能被跳过
2. **不要把生成物提交进 Git** —— Pages 产物可以让 CI 现场构建
3. **「本机能跑」不等于「哪里都能跑」** —— 硬编码路径这类问题只有真正跑一次 CI 才暴露

### 配套检查脚本

- `tools/analyze_repo_size.py` —— 各目录文件数/体积统计 + 瘦身方案评估
- `tools/_verify_ci_build.py` —— 干净 checkout 模拟 CI 构建并校验产物
- `tools/watch_deploy.py` —— 跟踪 deploy workflow 并验证线上
- `tools/glama_bigger_repo_test.py` —— 已收录样本的文件数对照
- `tools/glama_crawled_test.py` —— 检查 Glama 是否抓到过我们的工具
- `tools/glama_sitemap_all.py` —— 扫全部 sitemap 分片确认是否收录

## 第四十七章 Glama 收录判据最终清单（2026-12-25 收官）

| # | 判据 | 证据强度 | 我们的状态 |
|---|---|---|---|
| 1 | README < 1MB（contents API 可读） | 4/4 命中，0/4 未命中 | ✅ 926KB |
| 2 | README 里有 ```json mcpServers 块 | 4/4 命中，未命中样本（174 文件、有安装段、有 npx）唯独缺它 | ✅ 偏移 1220 |
| 3 | 根目录有语言清单文件 | 16/16 命中，0/8 未命中 | ✅ package.json + package-lock.json |
| 4 | 根目录有 glama.json | 6/8 命中 | ✅ |
| 5 | 根目录有 CLAUDE.md | 2/8 命中，0/4 未命中 | ✅ |
| 6 | 根目录有 .mcp.json | 常见约定 | ✅ |
| 7 | description 提到 MCP 且数字真实 | 5/8 命中，0/4 未命中 | ✅（曾写 764 条，实际 10715） |
| 8 | **仓库规模不极端** | 已收录样本 9-281 文件 | ✅ 35350 → **169** |
| 9 | **包类型不限**（npm/pypi/mcpb 都收） | npm/pypi 9/11，mcpb 1/1 | ✅ mcpb |

**已推翻的假设**（别再走）：
- ❌ glama.json 是必要条件
- ❌ 必须有 remotes（HTTP 端点）
- ❌ 收录有延迟（0Mattias/bettermemory 昨天推今天就收录）
- ❌ 官方 Registry 收录后 Glama 会自动收录
"""
    return


def main():
    with io.open(MANUAL, encoding='utf-8') as f:
        t = f.read()
    if '第四十六章 仓库规模可能是目录站收录的隐藏判据' in t:
        print('已存在，跳过')
        return
    t = t.rstrip() + '\n' + TEXT
    with io.open(MANUAL, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    print('已追加，总长度:', len(t))


if __name__ == '__main__':
    main()
