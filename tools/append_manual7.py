# -*- coding: utf-8 -*-
"""向交接手册追加第四十五章（Glama 八项判据总表 + 四轮排查的方法论修正）。"""
import io
import os

MANUAL = r'C:\Users\35282\.dsh\bot\workspace\运营CEO任务交接手册.md'

TEXT = r"""

## 第四十五章 Glama 收录判据总表与四轮排查的教训（2026-12-24 收官）

### 八项判据（全部已满足并用 contents API 验证）

| # | 判据 | 我们的状态 | 依据 |
|---|---|---|---|
| 1 | **README < 1MB**（contents API 可读） | ✅ 0.88MB，`encoding=base64` | 4/4 命中，0/4 未命中 |
| 2 | README 里有 ```json 代码块，内容是 `mcpServers` | ✅ 偏移 1220，在分类索引之前 | 4/4 命中 |
| 3 | 根目录有 `package.json`（语言清单） | ✅ workspaces=[mcp] | 16/16 命中 |
| 4 | 根目录有 `package-lock.json` | ✅ 已提交（从 .gitignore 移除） | 6/8 命中，0/4 未命中 |
| 5 | 根目录有 `CLAUDE.md` | ✅ | 2/8 命中，0/4 未命中 |
| 6 | 根目录有 `glama.json` | ✅ maintainers=[feng20100326] | 6/8 命中 |
| 7 | 仓库 **description 提到 MCP 且数字真实** | ✅ 原写"764条"（过期 14 倍）已改 | 5/8 命中，0/4 未命中 |
| 8 | 根目录有 `.mcp.json` | ✅ | 常见约定 |

### 被推翻的假设（记录下来避免重复走）

- ❌ **"glama.json 是收录必要条件"** —— 第二批 4 个样本都没有它但都被收录
- ❌ **"必须带 remotes（HTTP 端点）"** —— 实测 25 个条目：带 remotes 收录 1/14，
  不带 remotes 收录 7/11。Glama 反而更常收录纯 packages 型
- ❌ **"README 有 mcpServers 块就够了"** —— 前三轮修复全写在目录站读不到的文件里（>1MB）

### 四轮排查的真正教训

前三次结论都被后一次修正，根因是**每次只验证了一个假设，没有把"对方能读到什么"作为前置条件**。

**正确顺序**：
1. 先确认对方的**读取路径**（Glama 用 GitHub contents API，不是 raw）
2. 用**对方的读取方式**验证当前状态（`tools/readme_api_limit_test.py` 就是干这个的）
3. 再做特征统计（必须带未收录对照组）
4. 最后才动手改

**验证脚本必须与对方同路径**：
```python
# 错误：raw 读取能拿到就以为对方也能拿到
# 正确：用 contents API，检查 encoding 字段
d = api('/repos/OWNER/REPO/contents/README.md')
print(d['size'], d.get('encoding'))   # encoding='none' → 对方读不到
```

### 仍未解释的部分

八项判据齐了但 Glama 仍未收录。可能原因：
- Glama 的抓取队列有延迟（目录页只给 `Updated` 时间戳，不暴露队列）
- Glama 收录需要"被触发"（我们已出现在它的 author 聚合页，说明它知道我们这个账号）
- Claim 是另一条路（需 GitHub OAuth，本机只有 `gho_` token 没有密码，走不通）

**下一步**：若下一轮仍未收录，改攻 Claim 路径或换目录站，不要再猜判据。
"""

    return


def main():
    with io.open(MANUAL, encoding='utf-8') as f:
        t = f.read()
    if '第四十五章 Glama 收录判据总表' in t:
        print('已存在，跳过')
        return
    t = t.rstrip() + '\n' + TEXT
    with io.open(MANUAL, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    print('已追加，总长度:', len(t))


if __name__ == '__main__':
    main()
