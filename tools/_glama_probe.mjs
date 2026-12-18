// 探 Glama 的 MCP server 收录接口与 Add Server 流程
const task = await taskSpace("glama mcp probe");
const page = task.page("p1");

// 1) 我们的页面是否存在
await page.goto("https://glama.ai/mcp/servers/feng20100326/obscure-knowledge");
await new Promise(r => setTimeout(r, 3500));
const ours = await page.evaluate(`(() => ({
  url: location.href,
  title: document.title,
  text: (document.body.innerText || '').replace(/\\s+/g,' ').slice(0, 500)
}))()`);
console.log("OURS " + JSON.stringify(ours));

// 2) Add Server 页的表单结构
await page.goto("https://glama.ai/mcp/servers/add");
await new Promise(r => setTimeout(r, 3500));
const add = await page.evaluate(`(() => {
  const inputs = Array.from(document.querySelectorAll('input,textarea,select')).map(el => ({
    tag: el.tagName, name: el.name || null, type: el.type || null,
    placeholder: el.placeholder || null, id: el.id || null
  }));
  return {
    url: location.href,
    title: document.title,
    text: (document.body.innerText || '').replace(/\\s+/g,' ').slice(0, 900),
    inputs: inputs,
    buttons: Array.from(document.querySelectorAll('button,a[href*="github"],a[href*="login"]')).map(b => b.textContent.trim().slice(0,40)).filter(Boolean).slice(0,15)
  };
})()`);
console.log("ADD " + JSON.stringify(add));

// 3) 首页找"提交"入口的 href
await page.goto("https://glama.ai/mcp/servers");
await new Promise(r => setTimeout(r, 3000));
const links = await page.evaluate(`(() => {
  return Array.from(document.querySelectorAll('a'))
    .map(a => ({ href: a.getAttribute('href'), t: (a.textContent||'').trim().slice(0,40) }))
    .filter(x => x.href && /add|submit|new|register|contribute/i.test(x.href + ' ' + x.t))
    .slice(0, 20);
})()`);
console.log("LINKS " + JSON.stringify(links));
