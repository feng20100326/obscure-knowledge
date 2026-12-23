# -*- coding: utf-8 -*-
"""向交接手册追加第四十四章（README 1MB 限制 = 真正的拦路虎）。"""
import io
import os

MANUAL = r'C:\Users\35282\.dsh\bot\workspace\运营CEO任务交接手册.md'

TEXT = r"""

## 第四十四章 README 超过 1MB = 目录站根本读不到我们（2026-12-24 找到的真正拦路虎）

### 这是 Glama 收录失败的**真正**原因，前两轮修复都白做了

**GitHub contents API 对超过 1MB 的文件返回 `content: ""` 且 `encoding: "none"`** ——
不返回文件内容。任何用 contents API 读 README 的目录站，
从我们的 README 里**什么也读不到**：没有 mcpServers、没有安装命令、没有任何东西。

### 实测对比（2026-12-24）

| 仓库 | README 大小 | contents API 返回 |
|---|---|---|
| **我们（修复前）** | **2.64 MB** | `content` 长度 **0**，`encoding="none"` ❌ |
| 我们（修复后） | 0.88 MB | `content` 正常返回，解码后含 `mcpServers` ✅ |
| 06ketan/slideshot | 8.7 KB | 正常返回，含 mcpServers ✅ |
| ChenLiangChong/knowledgeGraph | 22.6 KB | 正常返回，含 mcpServers ✅ |
| LaserFocused-ee/ai-docs-mcp | 8.3 KB | 正常返回，含 mcpServers ✅ |

**所有已收录样本的 README 都是几 KB 到几十 KB 量级**，没有一个接近 1MB。

### 为什么会涨到 2.64MB

`build.py` 把**全部分类索引**写进 README（每个分类最多 50 条，648 个分类），
条目一多就逼近 3MB。这个索引原本是为了"GitHub 页面被百度收录快"，
但代价是**目录站完全读不到我们** —— 而用户的目标恰恰是「让 AI Agent 引用」。

### 修复（已在 build.py 固化）

```python
README_BUDGET = 900 * 1024   # 留出余量，确保远端 <1MB
...
used = sum(len(s.encode('utf-8')) + 1 for s in readme)
kept = []
for line in index_lines:
    sz = len(line.encode('utf-8')) + 1
    if used + sz > README_BUDGET:
        break
    kept.append(line); used += sz
readme += [ "完整分类索引（全部 N 个分类）见 CATEGORY_INDEX.md ..." ] + kept
# 完整索引另存，不丢数据
(ROOT / 'CATEGORY_INDEX.md').write_text('\n'.join(full_index), encoding='utf-8')
```

结果：README 926KB（mcpServers 块仍在偏移 1220，远在分类索引之前），
完整分类索引移到 `CATEGORY_INDEX.md`（3.37MB，给人看的，目录不读它）。

### 教训（比修复本身更重要）

> **修之前必须先确认对方「能看到什么」，并且用对方的读取方式验证。**

前两轮（12-23 的 mcpServers 块、12-24 早上的根 package.json）都是对的修复，
但都写在目录站**读不到的那个文件**里，所以毫无效果。
我用本机的 `raw.githubusercontent.com` 验证"远端已经有了"——那是**错的验证路径**，
因为目录站用的是 contents API。

**正确验证方式**：`tools/readme_api_limit_test.py` ——
用 contents API 读我们和已收录样本，对比 `encoding` 字段与解码后是否含 `mcpServers`。

### Glama 收录三判据（全部已满足并验证）

| # | 判据 | 状态 |
|---|---|---|
| 1 | README 里有 ```json 代码块，内容是 `mcpServers` 结构 | ✅ 偏移 1220，在分类索引之前 |
| 2 | 根目录有语言清单文件（package.json 等） | ✅ 根 package.json，workspaces=[mcp] |
| 3 | **README < 1MB（contents API 可读）** | ✅ 926KB，encoding=base64 |
"""


def main():
    with io.open(MANUAL, encoding='utf-8') as f:
        t = f.read()
    if '第四十四章 README 超过 1MB' in t:
        print('已存在，跳过')
        return
    t = t.rstrip() + '\n' + TEXT
    with io.open(MANUAL, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    print('已追加，总长度:', len(t))


if __name__ == '__main__':
    main()
