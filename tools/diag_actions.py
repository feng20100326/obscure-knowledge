# -*- coding: utf-8 -*-
"""诊断 GitHub Actions 失败：取 step 结果与 check-run 注解
用法：python tools/diag_actions.py [run_id]
"""
import json
import subprocess
import sys
import urllib.request as u


def token():
    p = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True, encoding='utf-8', errors='ignore')
    for line in (p.stdout or '').split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return ''


def main():
    run_id = sys.argv[1] if len(sys.argv) > 1 else None
    tok = token()
    h = {'Authorization': f'Bearer {tok}', 'User-Agent': 'dsh', 'Accept': 'application/vnd.github+json'}

    def get(url):
        return json.load(u.urlopen(u.Request(url, headers=h), timeout=45))

    if not run_id:
        runs = get('https://api.github.com/repos/feng20100326/obscure-knowledge/actions/runs?per_page=5')
        for r in runs.get('workflow_runs', []):
            print(f"{r['id']} {r['created_at']} {r['status']}/{r.get('conclusion')} {r['head_sha'][:8]}")
        return

    j = get(f'https://api.github.com/repos/feng20100326/obscure-knowledge/actions/runs/{run_id}')
    print('run:', j.get('name'), '| status:', j.get('status'), '| conclusion:', j.get('conclusion'))
    print('sha:', j.get('head_sha'))
    for job in j.get('jobs', []):
        print('JOB', job.get('name'), '->', job.get('conclusion'), 'id=', job.get('id'))
        for st in job.get('steps', []):
            print(f"   step {st.get('number')} {st.get('name')} -> {st.get('conclusion')}")
        try:
            ann = get('https://api.github.com/repos/feng20100326/obscure-knowledge'
                      f"/check-runs?job_id={job.get('id')}")
            for cr in ann.get('check_runs', []):
                out = cr.get('output', {})
                print('  CHECK', cr.get('name'), cr.get('conclusion'))
                if out.get('summary'):
                    print('   SUMMARY:', out['summary'][:800])
                for t in (out.get('annotations') or [])[:10]:
                    print('   ANN:', t.get('annotation_level'), (t.get('message') or '')[:400])
        except Exception as e:
            print('  ann err:', e)


if __name__ == '__main__':
    main()
