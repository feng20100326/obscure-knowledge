// 通过真实浏览器走 llmstxt.site 的提交表单（Next.js Server Action + 受控表单）
const SITE = "https://feng20100326.github.io/obscure-knowledge";
const FORM = {
  product: "偏门知识志 (Obscure Knowledge)",
  website: SITE + "/",
  name: "feng20100326",
  email: "2194421821@qq.com",
  llms_txt: SITE + "/llms.txt",
  llms_full_txt: SITE + "/llms-full.txt",
  note: "Chinese-language obscure knowledge base built from Chinese Wikipedia. Every entry carries its original source (book/chapter/author) and a confidence level, so LLM answers can cite them. Currently 6454 entries across 501 categories. Also available as an MCP server (search_knowledge / get_entry / list_categories). Site language is Chinese (zh-CN).",
};

const task = await taskSpace("llmstxt submit");
const page = task.page("p1");
await page.goto("https://llmstxt.site/submit");
await new Promise(r => setTimeout(r, 3000));

// React 受控组件：必须用原型 setter + input 事件才能触发 onChange
const fillResult = await page.evaluate(`(async () => {
  const data = ${JSON.stringify(FORM)};
  const setNative = (el, v) => {
    const proto = el instanceof HTMLTextAreaElement
      ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    const setter = Object.getOwnPropertyDescriptor(proto, 'value').set;
    setter.call(el, v);
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
  };
  const report = {};
  for (const [k, v] of Object.entries(data)) {
    const el = document.querySelector('[name="' + k + '"]');
    if (!el) { report[k] = 'MISSING'; continue; }
    setNative(el, v);
    report[k] = 'set';
  }
  await new Promise(r => setTimeout(r, 600));
  // 读回 React state 是否已更新（受控组件会回写 value）
  const readback = {};
  for (const k of Object.keys(data)) {
    const el = document.querySelector('[name="' + k + '"]');
    readback[k] = el ? el.value.slice(0, 40) : null;
  }
  const btn = document.querySelector('button[type="submit"]');
  return { report, readback, btnText: btn ? btn.textContent.trim() : null, btnDisabled: btn ? btn.disabled : null };
})()`);

console.log("FILL " + JSON.stringify(fillResult));

// 点提交
await page.evaluate(`(() => {
  const btn = document.querySelector('button[type="submit"]');
  if (btn) { btn.click(); return 'clicked'; }
  return 'no-button';
})()`);
await new Promise(r => setTimeout(r, 6000));

const result = await page.evaluate(`(() => ({
  url: location.href,
  text: (document.body.innerText || '').replace(/\\s+/g,' ').slice(0, 700)
}))()`);
console.log("RESULT " + JSON.stringify(result));
