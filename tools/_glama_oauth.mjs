// 找 Glama 的 OAuth 登录入口（GitHub / Google），准备走浏览器授权
const task = await taskSpace("glama oauth probe");
const page = task.page("p1");
await page.goto("https://glama.ai/mcp/servers");
await new Promise(r => setTimeout(r, 3500));
await page.evaluate(`(() => {
  const els = Array.from(document.querySelectorAll('a,button'));
  const hit = els.find(e => /add server/i.test(e.textContent || ''));
  if (hit) hit.click();
  return !!hit;
})()`);
await new Promise(r => setTimeout(r, 3500));

const info = await page.evaluate(`(() => {
  const oauth = Array.from(document.querySelectorAll('a[href*="oauth"], a[href*="auth"], form[action*="oauth"]'))
    .map(a => ({ href: a.getAttribute('href') || a.getAttribute('action'), text: (a.textContent||'').trim().slice(0,50) }));
  const allForms = Array.from(document.querySelectorAll('form')).map(f => ({
    action: f.getAttribute('action'), method: f.getAttribute('method'),
    fields: Array.from(f.querySelectorAll('input')).map(i => i.name).filter(Boolean),
    btn: (f.querySelector('button')||{}).title || (f.querySelector('button')||{}).textContent?.trim().slice(0,40)
  }));
  return { oauth: [...new Map(oauth.map(o=>[o.href+o.text, o])).values()], forms: allForms };
})()`);
console.log("OAUTH " + JSON.stringify(info));
