const task = await taskSpace("modelscope ming-image full snapshot");
const page = task.page("p1");
await page.goto("https://modelscope.cn/models?name=Ming-Image");
await new Promise(r => setTimeout(r, 4000));
for (let i = 0; i < 4; i++) {
  await page.evaluate("window.scrollTo(0, document.body.scrollHeight)");
  await new Promise(r => setTimeout(r, 1000));
}
const txt = await page.evaluate("document.body.innerText");
const idx = txt.indexOf("共找到");
const body = idx >= 0 ? txt.slice(idx) : txt;
const total = (body.match(/共找到\s*(\d+)/) || [])[1] || "?";

// 用 DOM 直接取仓库名 + 卡片文本（比纯文本回溯可靠）
const cards = await page.evaluate(`
  Array.from(document.querySelectorAll('a[href*="/models/"]'))
    .filter(a => {
      const h = a.getAttribute('href') || '';
      return h.includes('/models/') && /\\/models\\/[\\w-]+\\/[\\w.-]+/.test(h) && !h.includes('?');
    })
    .map(a => {
      const href = a.getAttribute('href');
      const repo = href.replace('/models/','').split('?')[0];
      // 向上找到包含日期的卡片容器
      let card = a;
      for (let i = 0; i < 6 && card.parentElement; i++) {
        card = card.parentElement;
        const t = (card.innerText || '');
        if (/20\\d{2}\\.\\d{2}\\.\\d{2}/.test(t)) break;
      }
      const t = (card.innerText || '').split('\\n').map(s => s.trim()).filter(Boolean);
      const date = (t.find(x => /^20\\d{2}\\.\\d{2}\\.\\d{2}$/.test(x)) || '');
      const di = t.indexOf(date);
      return {
        repo: repo,
        date: date,
        downloads: di >= 0 ? (t[di+1] || '') : '',
        likes: di >= 0 ? (t[di+2] || '') : '',
        tags: di > 0 ? t.slice(Math.max(0, di-4), di).join(' ') : '',
      };
    })
`);
const models = [];
const seen = new Set();
for (const c of cards) {
  if (!c.repo || seen.has(c.repo)) continue;
  if (!c.date) continue;
  seen.add(c.repo);
  models.push(c);
}

const fs = await import("node:fs");
const out = {
  time: new Date().toISOString(),
  total: Number(total),
  models: models,
  raw_head: body.slice(0, 1200),
};
fs.writeFileSync(
  "C:/Users/35282/.dsh/bot/workspace/knowledge-site/tools/_ms_full.json",
  JSON.stringify(out, null, 1),
  "utf8"
);
console.log("FULL_OK total=" + total + " models=" + models.length);

