# -*- coding: utf-8 -*-
"""跟踪 deploy workflow，并验证线上站点仍正常（验证 CI 构建路径可用）。"""
import json
import ssl
import subprocess
import time
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
PROXY = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
OPENERS = [
    u.build_opener(u.ProxyHandler({}), u.HTTPSHandler(context=CTX)),
    u.build_opener(u.ProxyHandler(PROXY), u.HTTPSHandler(context=CTX)),
]
REPO = 'feng20100326/obscure-knowledge'


def gh_token():
    p = subprocess.run(['git', 'credential', 'fill'],
                       input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def api(path, tok):
    h = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'dsh',
         'Accept': 'application/vnd.github+json'}
    for o in OPENERS:
        try:
            r = o.open(u.Request('https://api.github.com' + path, headers=h), timeout=90)
            return json.loads(r.read().decode())
        except Exception:
            pass
    return {}


def get(url):
    for o in OPENERS:
        try:
            r = o.open(u.Request(url, headers={'User-Agent': 'dsh'}), timeout=90)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    run_id = None
    for _ in range(30):
        runs = api('/repos/%s/actions/workflows/deploy.yml/runs?per_page=3' % REPO, tok)
        wl = runs.get('workflow_runs') or []
        if wl:
            run_id = wl[0]['id']
            print('run %s status=%s conclusion=%s' % (
                run_id, wl[0]['status'], wl[0].get('conclusion')))
            if wl[0]['status'] == 'completed':
                break
        time.sleep(8)
    if not run_id:
        print('NO RUN')
        return

    for _ in range(50):
        run = api('/repos/%s/actions/runs/%s' % (REPO, run_id), tok)
        if isinstance(run, dict) and run.get('status') == 'completed':
            print('conclusion:', run.get('conclusion'))
            break
        time.sleep(10)

    jobs = api('/repos/%s/actions/runs/%s/jobs' % (REPO, run_id), tok)
    for j in (jobs.get('jobs') or []):
        print('JOB:', j.get('name'), j.get('conclusion'))
        for s in j.get('steps', []):
            print('   ', s.get('name'), '->', s.get('conclusion'))

    print()
    print('=== 线上站点验证 ===')
    c, b = get('https://feng20100326.github.io/obscure-knowledge/api/manifest.json')
    if c == 200:
        try:
            j = json.loads(b)
            print('  manifest HTTP 200, total=', j.get('total') or j.get('entries'))
        except Exception:
            print('  manifest 非 JSON:', b[:120])
    else:
        print('  manifest HTTP', c)


if __name__ == '__main__':
    main()
