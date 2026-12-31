# -*- coding: utf-8 -*-
"""Fetch a URL with the usual fallback chain (direct -> proxy 7897 -> proxy 7890).

The proxy links are flaky (SSL EOF) and direct often works, so try all three.
"""
import ssl
import sys
import urllib.request as u

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

PROXIES = [
    {},
    {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'},
    {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'},
]


def fetch(url, headers=None, tries=3):
    last = None
    for attempt in range(tries):
        for px in PROXIES:
            op = u.build_opener(u.ProxyHandler(px), u.HTTPSHandler(context=CTX))
            try:
                r = op.open(u.Request(url, headers=headers or {'User-Agent': 'dsh'}), timeout=60)
                return r.read().decode('utf-8', 'replace')
            except Exception as e:
                last = e
    raise last


if __name__ == '__main__':
    url = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 4000
    txt = fetch(url)
    print(txt[:n])
