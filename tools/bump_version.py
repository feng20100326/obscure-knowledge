# -*- coding: utf-8 -*-
"""更新 mcp/server.json + mcp/package.json 的版本与真实数字（读 _seo_data.json）。

【12-26 修复】版本号原来硬编码成 VERSION='1.3.0' —— 而线上已经是 1.4.0。
照脚本原样跑会把版本**倒退**，Registry 侧就会出现「最新版本比旧版本还小」的荒谬状态。
与 build_mcpb.py 同一个病根（硬编码漂移），一并改成：**从现有 server.json 读当前版本，
自动 +1 patch**，也可显式 --set 指定版本。数字永远来自 _seo_data.json，不手写。
"""
import json
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEO = os.path.join(ROOT, '_seo_data.json')


def next_patch(cur):
    m = re.match(r'^(\d+)\.(\d+)\.(\d+)$', (cur or '').strip())
    if not m:
        return '1.0.1'
    return '%d.%d.%d' % (int(m.group(1)), int(m.group(2)), int(m.group(3)) + 1)


def main():
    seo = json.load(io.open(SEO, encoding='utf-8'))
    ca = seo['内容资产']
    total = ca['total']
    cats = ca['分类数']
    desc = ('检索并引用 %d 条可溯源的冷门知识（历史/矿物/药物/生物/语言/考据等 %d 个领域分类）。'
            '每条带原始出处（书名/章节/作者）、置信度分档与引用提示，支持 Agent 规范引用与溯源。'
            % (total, cats))

    p = os.path.join(ROOT, 'mcp', 'server.json')
    j = json.load(io.open(p, encoding='utf-8'))
    cur = j.get('version') or ''

    forced = None
    if '--set' in sys.argv:
        forced = sys.argv[sys.argv.index('--set') + 1]
    version = forced or next_patch(cur)

    print('BEFORE: version=%s desc=%s' % (cur, (j.get('description') or '')[:46]))
    j['version'] = version
    j['description'] = desc
    with io.open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(j, ensure_ascii=False, indent=2) + '\n')
    print('AFTER : version=%s desc=%s' % (version, desc))

    p2 = os.path.join(ROOT, 'mcp', 'package.json')
    j2 = json.load(io.open(p2, encoding='utf-8'))
    j2['version'] = version
    j2['description'] = desc
    with io.open(p2, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(j2, ensure_ascii=False, indent=2) + '\n')
    print('package.json version:', version)
    print('NEXT_VERSION=%s' % version)


if __name__ == '__main__':
    main()
