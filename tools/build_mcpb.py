# -*- coding: utf-8 -*-
"""构建 MCPB 包（Node stdio）：manifest.json + server.mjs + package.json 打包成 .mcpb zip。"""
import hashlib
import json
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MCP = os.path.join(ROOT, 'mcp')
OUT_DIR = os.path.join(ROOT, 'dist')
# 版本从 mcp/package.json 读，不在这里硬编码 ——
# 12-26 发现：这里写死 1.2.0 而 package.json 已是 1.3.0，导致包内 manifest 版本与
# server.json / Registry 记录不一致（对外发布的东西自己就对不上号）。
with open(os.path.join(MCP, 'package.json'), encoding='utf-8') as f:
    _PKG = json.load(f)
VERSION = _PKG['version']

# 描述里的条目数/分类数从 mcp/server.json 读（那是发到官方 Registry 的同一份元数据，
# 由 tools/bump_version.py 用真实统计刷新）。12-26 发现这里硬编码了 8891 条，
# 实际已 11000+ —— 对外发布的东西自己数字就对不上。
with open(os.path.join(MCP, 'server.json'), encoding='utf-8') as f:
    _SRV = json.load(f)
_DESC = _SRV.get('description', '')
_TOTAL = ''
_CATS = ''
import re as _re
_m = _re.search(r'(\d+)\s*条', _DESC)
if _m:
    _TOTAL = _m.group(1)
_m2 = _re.search(r'(\d+)\s*个领域分类', _DESC)
if _m2:
    _CATS = _m2.group(1)
_DESC_FULL = _DESC or ('检索并引用可溯源的冷门知识，每条带原始出处、置信度分档与引用提示。')
_LONG = (
    "偏门知识志 MCP 服务器：让 AI Agent 直接检索并引用可溯源的冷门知识。\n"
    + (("库覆盖历史、矿物、药物、生物、语言、考据等 %s 个领域分类，共 %s 条，"
        "每条都带原始出处（书名/章节/作者）、置信度分档（原文可查 / 存在争议 / 估算）与引用提示。\n\n"
        % (_CATS, _TOTAL)) if (_CATS and _TOTAL) else "")
    + "三个工具：\n"
    "- search_knowledge(query, limit)：关键词检索，返回标题、一句话结论、出处置信度与原文链接\n"
    "- get_entry(id)：取单条全文，含结论、正文、常见问答、原始出处、置信度\n"
    "- list_categories()：列出全部领域分类及条目数\n\n"
    "引用时必须同时保留出处与置信度两项——这是本库的核心价值，丢失出处即失去溯源能力。\n"
    "数据来源为中文维基百科条目，许可 CC BY-SA 4.0。"
)

MANIFEST = {
    "manifest_version": "0.3",
    "name": "obscure-knowledge-mcp",
    "display_name": "偏门知识志 (Obscure Knowledge)",
    "version": VERSION,
    "description": _DESC_FULL,
    "long_description": _LONG,
    "author": {
        "name": "feng20100326",
        "url": "https://github.com/feng20100326"
    },
    "repository": {
        "type": "git",
        "url": "https://github.com/feng20100326/obscure-knowledge.git",
        "directory": "mcp"
    },
    "homepage": "https://feng20100326.github.io/obscure-knowledge/",
    "documentation": "https://feng20100326.github.io/obscure-knowledge/AGENTS.md",
    "support": "https://github.com/feng20100326/obscure-knowledge/issues",
    "server": {
        "type": "node",
        "entry_point": "server.mjs",
        "mcp_config": {
            "command": "node",
            "args": ["${__dirname}/server.mjs"],
            "env": {
                "OBSCURE_SITE": "https://feng20100326.github.io/obscure-knowledge"
            }
        }
    },
    "tools": [
        {
            "name": "search_knowledge",
            "description": "检索冷门知识库，返回标题、一句话结论、出处置信度与原文链接"
        },
        {
            "name": "get_entry",
            "description": "按 id 取单条全文：结论、正文、问答、原始出处、置信度"
        },
        {
            "name": "list_categories",
            "description": "列出全部领域分类及条目数"
        }
    ],
    "keywords": [
        "knowledge-base",
        "chinese",
        "citation",
        "provenance",
        "llm",
        "rag",
        "agent",
        "wikipedia",
        "obscure-knowledge"
    ],
    "license": "MIT",
    "compatibility": {
        "claude_desktop": ">=0.10.0",
        "platforms": ["win32", "darwin", "linux"]
    }
}


def build():
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, 'obscure-knowledge-mcp.mcpb')
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', json.dumps(MANIFEST, ensure_ascii=False, indent=2))
        z.write(os.path.join(MCP, 'server.mjs'), 'server.mjs')
        z.write(os.path.join(MCP, 'package.json'), 'package.json')
        z.write(os.path.join(MCP, 'README.md'), 'README.md')
    h = hashlib.sha256()
    with open(out, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    digest = h.hexdigest()
    print('BUILT:', out)
    print('SIZE:', os.path.getsize(out))
    print('SHA256:', digest)
    with open(os.path.join(OUT_DIR, '_mcpb_sha256.txt'), 'w') as f:
        f.write(digest)
    # 校验 zip 内容
    with zipfile.ZipFile(out) as z:
        print('ZIP entries:', z.namelist())
        print('manifest ok:', json.loads(z.read('manifest.json'))['name'])
    return digest


if __name__ == '__main__':
    build()
