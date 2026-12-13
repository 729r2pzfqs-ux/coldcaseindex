#!/usr/bin/env python3
"""External link test. Reads each site's sitemap, collects the external links on every page,
requests each unique link once and prints the ones that fail.

  python3 .github/linkcheck.py coldcaseindex.com [more hosts...]

Verdicts: DEAD (404, 410 or the host name does not resolve), ERROR (other 4xx/5xx, TLS or
connection failure) and BLOCKED (401, 403, 429 or a timeout: usually the site refusing bots,
so check by hand before removing the link). Standard library only.
"""
import collections
import concurrent.futures as cf
import gzip
import html
import json
import re
import socket
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/131.0.0.0 Safari/537.36')
HEADERS = {'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
           'Accept-Language': 'en-US,en;q=0.9', 'Accept-Encoding': 'gzip'}
SKIP_HOSTS = ('googletagmanager.com', 'google-analytics.com', 'googlesyndication.com', 'mediavine.com',
              'fonts.googleapis.com', 'fonts.gstatic.com', 'schema.org', 'w3.org', 'ahrefs.com')
HREF = re.compile(r'<a\b[^>]*?\bhref\s*=\s*["\'](https?://[^"\'\s>]+)["\']', re.I)
LOC = re.compile(r'<loc>\s*([^<\s]+)\s*</loc>')
host_locks = collections.defaultdict(lambda: threading.Semaphore(2))


def fetch(url, timeout=25, limit=3_000_000):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(limit)
        if r.headers.get('Content-Encoding') == 'gzip':
            try:
                data = gzip.decompress(data)
            except Exception:
                pass
        return r.status, data.decode('utf-8', errors='replace')


def sitemap_urls(host):
    todo, pages, seen = [f'https://{host}/sitemap.xml'], [], set()
    while todo:
        u = todo.pop()
        if u in seen:
            continue
        seen.add(u)
        try:
            _, text = fetch(u, limit=60_000_000)
        except Exception as ex:
            print(f'  sitemap {u}: {ex}')
            continue
        locs = [html.unescape(x) for x in LOC.findall(text)]
        if '<sitemapindex' in text:
            todo += locs
        else:
            pages += locs
    return sorted(set(pages))


def page_links(url, host):
    for attempt in range(3):
        try:
            _, text = fetch(url)
            break
        except Exception:
            time.sleep(2 + 3 * attempt)
    else:
        return url, None
    out = set()
    for m in HREF.findall(text):
        link = html.unescape(m).split('#')[0]
        h = urllib.parse.urlsplit(link).hostname or ''
        if not h or h == host or h.endswith('.' + host) or any(h == s or h.endswith('.' + s) for s in SKIP_HOSTS):
            continue
        out.add(link)
    return url, out


def check(link):
    h = urllib.parse.urlsplit(link).hostname or ''
    code, note = None, ''
    with host_locks[h]:
        for attempt in range(3):
            try:
                req = urllib.request.Request(link, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=30) as r:
                    r.read(2000)
                    code, note = r.status, ''
                break
            except urllib.error.HTTPError as ex:
                code, note = ex.code, ''
                if ex.code in (404, 410):
                    break
            except urllib.error.URLError as ex:
                reason = ex.reason
                if isinstance(reason, socket.gaierror):
                    code, note = 'DNS', 'host name does not resolve'
                elif isinstance(reason, (socket.timeout, TimeoutError)):
                    code, note = 'TIMEOUT', ''
                elif isinstance(reason, ssl.SSLError):
                    code, note = 'TLS', str(reason)[:80]
                else:
                    code, note = 'CONN', str(reason)[:80]
            except (socket.timeout, TimeoutError):
                code, note = 'TIMEOUT', ''
            except Exception as ex:
                code, note = 'CONN', f'{type(ex).__name__}: {ex}'[:80]
            time.sleep(3 + 4 * attempt)
    if code in (404, 410, 'DNS'):
        verdict = 'DEAD'
    elif code in (401, 403, 405, 406, 429, 451, 999, 'TIMEOUT'):
        verdict = 'BLOCKED'
    elif isinstance(code, int) and code < 400:
        verdict = 'OK'
    else:
        verdict = 'ERROR'
    return link, verdict, code, note


def run(host):
    t0 = time.time()
    pages = sitemap_urls(host)
    print(f'## {host}: {len(pages)} sitemap pages', flush=True)
    where = collections.defaultdict(list)
    failed_pages = 0
    with cf.ThreadPoolExecutor(12) as ex:
        for url, links in ex.map(lambda u: page_links(u, host), pages):
            if links is None:
                failed_pages += 1
                continue
            for link in links:
                where[link].append(url)
    print(f'  {len(where)} unique external links, {failed_pages} pages could not be read, '
          f'{time.time() - t0:.0f}s', flush=True)
    results = []
    with cf.ThreadPoolExecutor(24) as ex:
        for res in ex.map(check, sorted(where)):
            results.append(res)
    counts = collections.Counter(v for _, v, _, _ in results)
    print(f'  result: {dict(counts)}, {time.time() - t0:.0f}s', flush=True)
    rows = []
    for link, verdict, code, note in sorted(results, key=lambda r: (r[1], str(r[2]), r[0])):
        if verdict == 'OK':
            continue
        srcs = sorted(where[link])
        rows.append({'site': host, 'verdict': verdict, 'code': code, 'link': link, 'pages': len(srcs),
                     'example': srcs[0], 'note': note})
        print('RESULT ' + json.dumps(rows[-1], ensure_ascii=False), flush=True)
    return {'site': host, 'pages': len(pages), 'links': len(where), 'counts': dict(counts), 'rows': rows}


def main():
    socket.setdefaulttimeout(35)
    report = [run(h) for h in sys.argv[1:]]
    with open('linkcheck-report.json', 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    for r in report:
        print(f'SUMMARY {r["site"]}: {r["pages"]} pages, {r["links"]} links, {r["counts"]}')


if __name__ == '__main__':
    main()
