const task = await taskSpace("github budget edit");
const page = task.page("p1");
const EDIT = "https://github.com/settings/billing/budgets/358d6fba-14f2-46db-8617-dc0a9db34bd3/edit";

// ① 上次保存到底生效没有：重新打开表单看金额
await page.goto(EDIT);
await new Promise(r => setTimeout(r, 4500));
const st = await page.evaluate(`(() => ({
  amount: (document.querySelector('input[name="budget-amount"]')||{}).value,
  alerts: Array.from(document.querySelectorAll('input[name="alert-checkbox"]')).map(i => i.checked),
  heading: (document.body.innerText||'').split('\\n').map(s=>s.trim()).filter(Boolean).slice(0,3),
  saveDisabled: (Array.from(document.querySelectorAll('button')).find(b=>((b.innerText||'').trim()).toLowerCase()==='update budget')||{}).disabled,
  errors: Array.from(document.querySelectorAll('[role="alert"], .flash, .error, [data-testid]'))
    .map(e => (e.innerText||'').trim()).filter(Boolean).slice(0,8)
}))()`);
console.log("FORM_STATE:", JSON.stringify(st));

// ② 如果还是 0，用 React 受控 setter + 事件 + Enter 提交
if (String(st.amount) !== "5") {
  const r = await page.evaluate(`(() => {
    const inp = document.querySelector('input[name="budget-amount"]');
    if (!inp) return 'NO_INPUT';
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    setter.call(inp, '5');
    inp.dispatchEvent(new Event('input', {bubbles: true}));
    inp.dispatchEvent(new Event('change', {bubbles: true}));
    const btn = Array.from(document.querySelectorAll('button')).find(b => ((b.innerText||'').trim()).toLowerCase()==='update budget');
    if (!btn) return 'NO_BTN';
    btn.disabled = false;
    btn.click();
    return 'CLICKED2';
  })()`);
  console.log("RETRY:", r);
  await new Promise(r => setTimeout(r, 5000));
} else {
  console.log("金额已是 5，上次保存生效");
}

// ③ 再看列表
await page.goto("https://github.com/settings/billing/budgets");
await new Promise(r => setTimeout(r, 4500));
const after = await page.evaluate(`(() => {
  const rows = Array.from(document.querySelectorAll('table tr')).map(r =>
    (r.innerText||'').replace(/\\s+/g,' ').trim()).filter(Boolean);
  return {actions: rows.filter(r=>/Actions/.test(r)), blocked: (document.body.innerText||'').includes('Usage blocked')};
})()`);
console.log("LIST:", JSON.stringify(after, null, 1));
