# -*- coding: utf-8 -*-
"""触发官方 MCP Registry 发布工作流并跟踪结果。"""
import json
import ssl
import subprocess
import time
import urllib.request as u
import urllib.error

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
REPO = 'feng20100326/obscure-knowledge'
WF = 'publish-mcp-registry.yml'


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok, method='GET', data=None):
    body = json.dumps(data).encode() if data is not None else None
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://api.github.com' + path, data=body,
                                 headers=h, method=method), timeout=60)
            return r.getcode(), json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, {}


def main():
    tok = gh_token()
    c, r = api('/repos/%s/actions/workflows/%s/dispatches' % (REPO, WF), tok,
               method='POST', data={'ref': 'main'})
    print('dispatch:', c, str(r)[:200])

    # 找最新一次运行
    run_id = None
    for _ in range(30):
        c, runs = api('/repos/%s/actions/workflows/%s/runs?per_page=5' % (REPO, WF), tok)
        if isinstance(runs, dict) and runs.get('workflow_runs'):
            run = runs['workflow_runs'][0]
            run_id = run['id']
            print('run id=%s status=%s conclusion=%s url=%s' % (
                run_id, run['status'], run.get('conclusion'), run['html_url']))
            if run['status'] == 'completed':
                break
        time.sleep(6)
    if not run_id:
        print('NO RUN FOUND')
        return

    # 跟踪直到完成
    for _ in range(60):
        c, run = api('/repos/%s/actions/runs/%s' % (REPO, run_id), tok)
        if isinstance(run, dict):
            print('  status=%s conclusion=%s' % (run.get('status'), run.get('conclusion')))
            if run.get('status') == 'completed':
                print('URL:', run.get('html_url'))
                break
        time.sleep(10)

    # 打印日志
    c, jobs = api('/repos/%s/actions/runs/%s/jobs' % (REPO, run_id), tok)
    if isinstance(jobs, dict):
        for j in jobs.get('jobs', []):
            print('JOB:', j.get('name'), j.get('status'), j.get('conclusion'))
            for s in j.get('steps', []):
                print('   step:', s.get('name'), '->', s.get('conclusion'))


if __name__ == '__main__':
    main()
