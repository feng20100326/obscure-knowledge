# -*- coding: utf-8 -*-
"""端到端验证：按 README 给的路径启动 MCP server，跑一次真实 tools/list + tools/call。

Windows 下 select() 不支持管道，改用后台线程读 stdout。
"""
import json
import os
import queue
import subprocess
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, 'mcp', 'server.mjs')


def reader(stream, q):
    for line in iter(stream.readline, ''):
        line = line.strip()
        if line:
            try:
                q.put(json.loads(line))
            except Exception:
                pass


def main():
    env = dict(os.environ)
    env['OBSCURE_SITE'] = 'https://feng20100326.github.io/obscure-knowledge'
    p = subprocess.Popen(['node', SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, encoding='utf-8',
                         bufsize=1, env=env, cwd=ROOT)
    q = queue.Queue()
    threading.Thread(target=reader, args=(p.stdout, q), daemon=True).start()
    errbuf = []
    threading.Thread(target=lambda: errbuf.append(p.stderr.read()), daemon=True).start()

    def send(obj):
        p.stdin.write(json.dumps(obj) + '\n')
        p.stdin.flush()

    def wait_id(want, timeout=30):
        end = time.time() + timeout
        while time.time() < end:
            try:
                m = q.get(timeout=1)
            except queue.Empty:
                continue
            if m.get('id') == want:
                return m
        return None

    try:
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                         "clientInfo": {"name": "probe", "version": "1.0"}}})
        m = wait_id(1)
        if not m:
            print('NO initialize response')
            print('stderr:', (errbuf[0] if errbuf else '')[:600])
            return
        r = m.get('result', {})
        print('initialize -> OK  serverInfo=', json.dumps(r.get('serverInfo', {}), ensure_ascii=False))
        send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})

        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        m = wait_id(2)
        tools = (m or {}).get('result', {}).get('tools', [])
        print('tools/list -> %d 个工具:' % len(tools))
        for t in tools:
            print('   -', t.get('name'), '|', (t.get('description') or '')[:60])

        send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
              "params": {"name": "search_knowledge",
                         "arguments": {"query": "雪花", "limit": 2}}})
        m = wait_id(3, 45)
        if m and 'result' in m:
            print('tools/call(search_knowledge) ->')
            print('  ', json.dumps(m['result'], ensure_ascii=False)[:500])
        else:
            print('tools/call -> 无结果', str(m)[:200])
    finally:
        try:
            p.stdin.close()
            p.terminate()
            p.wait(timeout=5)
        except Exception:
            p.kill()


if __name__ == '__main__':
    main()
