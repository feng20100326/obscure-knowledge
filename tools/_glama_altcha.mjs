// 抓 Glama Add Server 表单的 Altcha 挑战配置（challenge / verifyurl / 字段结构）
const task = await taskSpace("glama altcha probe");
const page = task.page("p1");
await page.goto("https://glama.ai/mcp/servers");
await new Promise(r => setTimeout(r, 3500));
await page.evaluate(`(() => {
  const els = Array.from(document.querySelectorAll('a,button'));
  const hit = els.find(e => /add server/i.test(e.textContent || ''));
  if (hit) hit.click();
  return !!hit;
})()`);
await new Promise(r => setTimeout(r, 4000));

const info = await page.evaluate(`(() => {
  const ac = document.querySelector('altcha-checkbox');
  const attrs = {};
  if (ac) { for (const a of ac.attributes) attrs[a.name] = a.value; }
  const hidden = Array.from(document.querySelectorAll('input[type="hidden"]')).map(i => ({ name: i.name, value: (i.value||'').slice(0,200) }));
  // 找可能的 challenge 载荷
  const scripts = Array.from(document.querySelectorAll('script')).map(s => s.textContent || '').join('\\n');
  const ch = scripts.match(/challenge[A-Za-z]*\\s*[:=]\\s*["'\\x60]([^"'\\x60]{10,200})["'\\x60]/g) || [];
  return {
    altchaAttrs: attrs,
    hidden: hidden.filter(h => /altcha|challenge|cf/i.test(h.name) || h.value.length > 20),
    allHiddenNames: hidden.map(h => h.name),
    challengeHits: ch.slice(0, 6),
    formHtml: (document.querySelector('form') || {}).outerHTML ? document.querySelector('form').outerHTML.slice(0, 1500) : null,
    verifyUrls: [...new Set((scripts.match(/["'\\x60](\\/api\\/[^"'\\x60]*altcha[^"'\\x60]*)["'\\x60]/gi) || []))].slice(0,6)
  };
})()`);
console.log("ALTCHA " + JSON.stringify(info));
