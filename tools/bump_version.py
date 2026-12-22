# -*- coding: utf-8 -*-
"""更新 mcp/server.json + mcp/package.json 的版本与真实数字（读 _seo_data.json）。"""
import json
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEO = os.path.join(ROOT, '_seo_data.json')

VERSION = '1.3.0'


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
    print('BEFORE: version=%s desc=%s' % (j.get('version'), j.get('description')[:40]))
    j['version'] = VERSION
    j['description'] = desc
    with io.open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(j, ensure_ascii=False, indent=2) + '\n')
    print('AFTER : version=%s desc=%s' % (VERSION, desc))

    p2 = os.path.join(ROOT, 'mcp', 'package.json')
    j2 = json.load(io.open(p2, encoding='utf-8'))
    j2['version'] = VERSION
    j2['description'] = desc
    with io.open(p2, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(j2, ensure_ascii=False, indent=2) + '\n')
    print('package.json version:', VERSION)


if __name__ == '__main__':
    main()
