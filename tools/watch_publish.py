# -*- coding: utf-8 -*-
"""跟踪 MCP Registry 发布工作流直到结束，并验证 Registry 收录。"""
import json
import ssl
import subprocess
import sys
import time
import urllib.request as u
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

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
            r = o.open(u.Request(url, headers={'User-Agent': 'dsh',
                                               'Accept': 'application/json'}), timeout=60)
            return r.getcode(), r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:
            pass
    return None, ''


def main():
    tok = gh_token()
    run_id = None
    for _ in range(40):
        runs = api('/repos/%s/actions/workflows/%s/runs?per_page=5' % (REPO, WF), tok)
        if isinstance(runs, dict) and runs.get('workflow_runs'):
            run = runs['workflow_runs'][0]
            run_id = run['id']
            print('run %s status=%s conclusion=%s' % (run_id, run['status'], run.get('conclusion')))
            if run['status'] == 'completed':
                break
        time.sleep(8)
    if not run_id:
        print('NO RUN')
        return

    for _ in range(40):
        run = api('/repos/%s/actions/runs/%s' % (REPO, run_id), tok)
        if isinstance(run, dict):
            print('  status=%s conclusion=%s' % (run.get('status'), run.get('conclusion')))
            if run.get('status') == 'completed':
                break
        time.sleep(10)

    jobs = api('/repos/%s/actions/runs/%s/jobs' % (REPO, run_id), tok)
    if isinstance(jobs, dict):
        for j in jobs.get('jobs', []):
            print('JOB:', j.get('name'), j.get('conclusion'))
            for s in j.get('steps', []):
                print('   ', s.get('name'), '->', s.get('conclusion'))

    print()
    print('=== Registry 收录验证 ===')
    # 12-26 修复：原来硬编码盯 '1.3.0'，无论发的是哪个版本都去查 1.3.0，
    # 打印的「>>> v1.3.0 已收录 ✓」其实是**旧版本早就收录过**，
    # 会给出「新版发布成功」的假象。改成盯本次实际发布的版本。
    want = (sys.argv[1] if len(sys.argv) > 1 else '') or ''
    want = want.strip().lstrip('vV')      # 「v1.6.0」与「1.6.0」都接受（Registry 里不带 v）
    if not want:
        try:
            sj = json.loads((ROOT / 'mcp' / 'server.json').read_text(encoding='utf-8'))
            want = sj.get('version') or ''
        except Exception:
            want = ''
    print('  盯版本：%s' % (want or '(未知)'))
    for _ in range(6):
        c, b = get('https://registry.modelcontextprotocol.io/v0.1/servers/'
                   'io.github.feng20100326%2Fobscure-knowledge/versions')
        if c == 200:
            j = json.loads(b)
            for s in j.get('servers', []):
                srv = s['server']
                meta = s.get('_meta', {}).get('io.modelcontextprotocol.registry/official', {})
                print('  version=%s status=%s published=%s isLatest=%s' % (
                    srv.get('version'), meta.get('status'), meta.get('publishedAt'),
                    meta.get('isLatest')))
                pk = srv.get('packages', [{}])[0]
                print('  package:', pk.get('registryType'), '|', (pk.get('identifier') or '')[-70:])
                print('  desc:', (srv.get('description') or '')[:70])
            if want and any(s['server'].get('version') == want for s in j.get('servers', [])):
                print('  >>> v%s 已收录 ✓' % want)
                return
            if not want and any(s['server'].get('version') for s in j.get('servers', [])):
                print('  >>> Registry 有版本记录（未指定目标版本）')
                return
        time.sleep(15)
    print('  v%s 暂未出现在 Registry' % (want or '?'))


if __name__ == '__main__':
    main()
