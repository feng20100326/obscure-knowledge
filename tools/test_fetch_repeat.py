# -*- coding: utf-8 -*-
"""定位 Node fetch 间歇性 'fetch failed' 的根因：
多次请求同一 URL，统计失败率与错误细节（cause）。
"""
import os
import subprocess
import tempfile

URL = 'https://feng20100326.github.io/obscure-knowledge/api/search-index.json'

JS = r"""
const url = process.argv[2];
const n = parseInt(process.argv[3] || '6', 10);
(async () => {
  for (let i = 0; i < n; i++) {
    const t0 = Date.now();
    try {
      const r = await fetch(url, {headers: {'User-Agent': 'obscure-knowledge-mcp/1.0 (+agent-citation)'}});
      const txt = await r.text();
      console.log(i, 'OK', r.status, (txt.length/1024).toFixed(0)+'KB', (Date.now()-t0)+'ms');
    } catch (e) {
      const c = e.cause || {};
      console.log(i, 'FAIL', e.message, '| cause:', c.code || '', c.message || '', c.errno || '',
                  '| syscall:', c.syscall || '', (Date.now()-t0)+'ms');
    }
  }
})();
"""


def main():
    with tempfile.NamedTemporaryFile('w', suffix='.mjs', delete=False, encoding='utf-8') as f:
        f.write(JS)
        path = f.name
    env = dict(os.environ)
    for label, extra in (
        ('默认环境', {}),
        ('NODE_USE_ENV_PROXY=1', {'NODE_USE_ENV_PROXY': '1'}),
        ('直连（清空代理变量）', {'HTTP_PROXY': '', 'HTTPS_PROXY': '', 'http_proxy': '', 'https_proxy': ''}),
    ):
        e = dict(env)
        e.update(extra)
        print('===', label, '===')
        p = subprocess.run(['node', path, URL, '6'], capture_output=True, text=True,
                           encoding='utf-8', timeout=300, env=e)
        for line in (p.stdout or '').split('\n'):
            if line.strip():
                print('  ', line)
        if p.returncode:
            print('   stderr:', (p.stderr or '')[:300])
        print()
    os.unlink(path)


if __name__ == '__main__':
    main()
