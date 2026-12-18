// 读 Glama MCP Directory API 参考文档的正文（渲染后）
const task = await taskSpace("glama api ref");
const page = task.page("p1");
await page.goto("https://glama.ai/mcp/reference");
await new Promise(r => setTimeout(r, 4000));
const body = await page.evaluate(`(() => {
  const main = document.querySelector('main') || document.body;
  const txt = (main.innerText || '').replace(/\\n{3,}/g,'\\n\\n');
  // 抽取代码块（端点定义）
  const codes = Array.from(document.querySelectorAll('pre, code')).map(e => e.textContent.trim()).filter(Boolean);
  const links = Array.from(document.querySelectorAll('a')).map(a=>a.getAttribute('href')).filter(h=>h && /api|docs|reference|openapi|swagger/i.test(h));
  return { text: txt.slice(0, 6000), codes: codes.slice(0, 20), links: [...new Set(links)].slice(0,20) };
})()`);
console.log("DOC " + JSON.stringify(body));
