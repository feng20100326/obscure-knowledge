// Glama GitHub OAuth 授权：走完登录拿会话
const task = await taskSpace("glama github oauth");
const page = task.page("p1");
await page.goto("https://glama.ai/oauth/github/auth?returnPath=/mcp/servers");
await new Promise(r => setTimeout(r, 5000));

let state = await page.evaluate(`(() => ({
  url: location.href,
  title: document.title,
  text: (document.body.innerText || '').replace(/\\s+/g,' ').slice(0, 700),
  hasPassword: !!document.querySelector('input[type=password]'),
  buttons: Array.from(document.querySelectorAll('button,input[type=submit]')).map(b => (b.value || b.textContent || '').trim().slice(0,40)).filter(Boolean).slice(0,10)
}))()`);
console.log("STEP1 " + JSON.stringify(state));

// 如果落在 GitHub 授权页，点 Authorize
if (/github\.com/.test(state.url)) {
  const clicked = await page.evaluate(`(() => {
    const btns = Array.from(document.querySelectorAll('button,input[type=submit]'));
    const hit = btns.find(b => /authorize|授权|approve/i.test((b.value||'')+(b.textContent||'')));
    if (hit) { hit.click(); return (hit.value||hit.textContent||'').trim().slice(0,30); }
    return null;
  })()`);
  console.log("AUTH_CLICK " + JSON.stringify(clicked));
  await new Promise(r => setTimeout(r, 6000));
  state = await page.evaluate(`(() => ({
    url: location.href, title: document.title,
    text: (document.body.innerText || '').replace(/\\s+/g,' ').slice(0, 700),
    hasPassword: !!document.querySelector('input[type=password]')
  }))()`);
  console.log("STEP2 " + JSON.stringify(state));
}
