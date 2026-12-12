const task = await taskSpace("modelscope ming-image snapshot");
const page = task.page("p1");
await page.goto("https://modelscope.cn/models?name=Ming-Image");
await new Promise(r => setTimeout(r, 4000));
for (let i = 0; i < 3; i++) {
  await page.evaluate("window.scrollTo(0, document.body.scrollHeight)");
  await new Promise(r => setTimeout(r, 1000));
}
const txt = await page.evaluate("document.body.innerText");
// 只取结果区（从"共找到"开始），去掉固定导航噪音
const idx = txt.indexOf("共找到");
const body = idx >= 0 ? txt.slice(idx) : txt;
const fs = await import("node:fs");
fs.writeFileSync(
  "C:/Users/35282/.dsh/bot/workspace/knowledge-site/tools/_ms_snapshot.txt",
  body.slice(0, 8000),
  "utf8"
);
const m = body.match(/共找到\s*(\d+)/);
console.log("SNAPSHOT_OK count=" + (m ? m[1] : "?") + " bytes=" + body.slice(0, 8000).length);
