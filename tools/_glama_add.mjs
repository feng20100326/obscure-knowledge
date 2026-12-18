// Glama Add Server 流程探查：点击 Add Server 看要求
const task = await taskSpace("glama add server");
const page = task.page("p1");
await page.goto("https://glama.ai/mcp/servers");
await new Promise(r => setTimeout(r, 3500));

// 找 Add Server 按钮并点击
const clicked = await page.evaluate(`(() => {
  const els = Array.from(document.querySelectorAll('a,button'));
  const hit = els.find(e => /add server/i.test(e.textContent || ''));
  if (!hit) return { ok: false, found: els.map(e=>(e.textContent||'').trim()).filter(Boolean).slice(0,25) };
  const info = { ok: true, tag: hit.tagName, href: hit.getAttribute('href') };
  hit.click();
  return info;
})()`);
console.log("CLICK " + JSON.stringify(clicked));
await new Promise(r => setTimeout(r, 5000));

const after = await page.evaluate(`(() => ({
  url: location.href,
  title: document.title,
  text: (document.body.innerText || '').replace(/\\s+/g,' ').slice(0, 1200),
  inputs: Array.from(document.querySelectorAll('input,textarea,select')).map(el => ({
    tag: el.tagName, name: el.name || null, type: el.type || null,
    placeholder: el.placeholder || null, id: el.id || null
  })),
  buttons: Array.from(document.querySelectorAll('button')).map(b => (b.textContent||'').trim().slice(0,40)).filter(Boolean).slice(0,15)
}))()`);
console.log("AFTER " + JSON.stringify(after));
