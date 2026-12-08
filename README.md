# 偏门知识志 · 独立站

可溯源的冷门知识库，为「被 AI 引用、被搜索引擎收录」而写。

## 站点结构
```
knowledge-site/
├── content/knowledge.json     # 内容源（唯一事实来源，迭代只改这里）
├── tools/build.py             # 生成器：HTML + JSON-LD + llms.txt + API + sitemap
├── tools/verify.py            # AEO 元素自检
├── tools/collect_seo.py       # 收录数据采集
├── tools/send_report.py       # 每日邮件汇报（SMTP）
├── tools/iterate.py           # 每日迭代：体检→补内容→重建→验证
└── static/                    # 生成产物（由 build.py 产出，已部署）
    ├── index.html
    ├── entries/*.html          # 每条知识独立页
    ├── llms.txt                # 给 AI 爬虫的索引
    ├── api/knowledge.json      # 机器可读全量数据
    ├── sitemap.xml / robots.txt
    └── assets/style.css
```

## AEO 设计（为什么这样写）
1. **结论前置**：每页第一屏就是「一句话结论」，LLM 抓取优先取前段
2. **出处可溯源**：每条标注原书 + 章节 + 作者，AI 引用时可带出处 → 更愿意引用
3. **置信度显式标注**：`原文可查 / 估算值 / 存在争议 / 一手实测`，避免被当硬结论引用而翻车
4. **引用提示**：每条写明「怎样引用才不出错」，这是被引用率的关键
5. **结构化数据**：Article + FAQPage 双 JSON-LD，Article 内含 citation 字段
6. **FAQ 区块**：用问答对形式承载要点，便于 AI 直接抽取成答案
7. **机器可读出口**：`llms.txt`（给爬虫）+ `/api/knowledge.json`（给程序）
8. **独家一手数据**：如「抖音藏赞比/评赞比实测」这类全网没有的数据，是被引用价值最高的内容

## 迭代流程
```
content/knowledge.json  →  build.py  →  static/  →  GitHub Pages
                              ↑
         每日体检（收录情况/死链/结构缺失）→ 补条目 → 回写
```

## 本地预览
```powershell
cd static; python -m http.server 8765 --bind 127.0.0.1
# http://127.0.0.1:8765/
```
