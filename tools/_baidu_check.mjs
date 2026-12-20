// 用真实浏览器测百度收录（脚本直连会被反爬）
const task = await taskSpace("baidu index check");
const page = task.page("p1");
const SITE = "feng20100326.github.io/obscure-knowledge";
const queries = [
  ["site:域名", `site:${SITE}`],
  ["仓库名", "feng20100326 obscure-knowledge"],
  ["站点名", "偏门知识志"],
];
for (const [label, q] of queries) {
  await page.goto("https://www.baidu.com/s?wd=" + encodeURIComponent(q));
  await new Promise(r => setTimeout(r, 3500));
  const r = await page.evaluate(`(() => {
    const body = document.body.innerText || '';
    const titles = Array.from(document.querySelectorAll('h3')).map(h => h.innerText.trim().slice(0,70));
    const hasCaptcha = /安全验证|请输入验证码|网络不给力/.test(body);
    return {
      domainHit: (body.match(/obscure-knowledge/gi) || []).length,
      titles: titles.slice(0, 6),
      hasCaptcha,
      snippet: body.replace(/\\s+/g,' ').slice(0, 300)
    };
  })()`);
  console.log("BAIDU[" + label + "] " + JSON.stringify(r));
}
