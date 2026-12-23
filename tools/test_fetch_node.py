# -*- coding: utf-8 -*-
"""诊断 Node fetch 拿不到 GitHub Pages 的原因，并给出修复方案对比。"""
import json
import os
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

JS = r"""
const url = process.argv[2];
const opts = process.argv[3] ? {dispatcher: undefined} : {};
(async () => {
  const t0 = Date.now();
  try {
    const r = await fetch(url, {headers: {'User-Agent': 'obscure-knowledge-mcp/1.0 (+agent-citation)'}});
    const txt = await r.text();
    console.log('OK', r.status, (txt.length/1024).toFixed(1)+'KB', (Date.now()-t0)+'ms');
  } catch (e) {
    console.log('FAIL', e.message || String(e), (e.cause && e.cause.message) || '', (Date.now()-t0)+'ms');
  }
})();
"""


def run(js, url, env=None):
    with tempfile.NamedTemporaryFile('w', suffix='.mjs', delete=False, encoding='utf-8') as f:
        f.write(js)
        path = f.name
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run(['node', path, url], capture_output=True, text=True, encoding='utf-8',
                       timeout=90, env=e)
    os.unlink(path)
    return (p.stdout or '').strip() + ((' | ERR ' + (p.stderr or '')[:200]) if p.returncode else '')


def main():
    url = 'https://feng20100326.github.io/obscure-knowledge/api/search-index.json'
    print('=== A. 默认环境（当前 node 的 fetch）===')
    print('  ', run(JS, url))

    print()
    print('=== B. 环境变量里有代理吗 ===')
    for k in ('HTTP_PROXY', 'http_proxy', 'HTTPS_PROXY', 'https_proxy',
              'NO_PROXY', 'no_proxy'):
        v = os.environ.get(k)
        print('  %-12s = %s' % (k, v))

    print()
    print('=== C. 显式指定代理的 fetch（undici ProxyAgent）===')
    js_proxy = r"""
import { ProxyAgent, setGlobalDispatcher } from 'undici';
const url = process.argv[2];
const proxy = process.argv[3];
setGlobalDispatcher(new ProxyAgent(proxy));
(async () => {
  const t0 = Date.now();
  try {
    const r = await fetch(url, {headers: {'User-Agent': 'obscure-knowledge-mcp/1.0'}});
    const txt = await r.text();
    console.log('OK', r.status, (txt.length/1024).toFixed(1)+'KB', (Date.now()-t0)+'ms');
  } catch (e) {
    console.log('FAIL', e.message || String(e), (e.cause && e.cause.message) || '');
  }
})();
"""
    # undici 是 node 内置但需 import from 'undici' —— Node 24 可能未暴露为独立模块
    for proxy in ('http://127.0.0.1:7897', 'http://127.0.0.1:7890'):
        try:
            print('  %s -> %s' % (proxy, run(js_proxy, url, {'HTTPS_PROXY': proxy, 'HTTP_PROXY': proxy})))
        except Exception as e:
            print('  %s -> err %s' % (proxy, e))

    print()
    print('=== D. NODE_USE_ENV_PROXY（Node 24 内置支持环境变量代理）===')
    try:
        print('  ', run(JS, url, {'NODE_USE_ENV_PROXY': '1', 'HTTPS_PROXY': 'http://127.0.0.1:7897',
                                  'HTTP_PROXY': 'http://127.0.0.1:7897'}))
    except Exception as e:
        print('  err', e)


if __name__ == '__main__':
    main()
