#!/usr/bin/env python3
"""Refresh data/death-row-rosters/texas.json from the Texas Department of Criminal Justice.

Reads three public tables on tdcj.texas.gov (current death row, executions since 1982 and
scheduled executions) and writes one JSON file. It refuses to write if a table is missing,
has unexpected headers, or shrank by more than 10 percent, so a site redesign cannot empty the page.

Usage:  python3 scripts/fetch_texas_death_row.py            (fetch from the web)
        python3 scripts/fetch_texas_death_row.py DIR        (read saved <name>.html files from DIR)
"""
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'death-row-rosters', 'texas.json')
BASE = 'https://www.tdcj.texas.gov/death_row/'
PAGES = {'onRow': 'inmates_on_dr', 'executed': 'executed_inmates', 'scheduled': 'scheduled_executions'}
SUFFIXES = {'jr', 'sr', 'ii', 'iii', 'iv'}
MONTHS = {m: i + 1 for i, m in enumerate(['january', 'february', 'march', 'april', 'may', 'june', 'july',
                                          'august', 'september', 'october', 'november', 'december'])}


def get(name, src_dir):
    if src_dir:
        with open(os.path.join(src_dir, name + '.html'), encoding='utf-8', errors='replace') as f:
            return f.read()
    req = urllib.request.Request(BASE + name + '.html', headers={'User-Agent': 'Mozilla/5.0 (static site build)'})
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode('utf-8', errors='replace')
    time.sleep(2)
    return text


def rows(text):
    out = []
    for r in re.findall(r'<tr.*?</tr>', text, re.S):
        out.append([' '.join(html.unescape(re.sub(r'<[^>]+>', '', c)).replace('\xa0', ' ').split())
                    for c in re.findall(r'<t[hd].*?</t[hd]>', r, re.S)])
    return [r for r in out if r]


def iso(d):
    m = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})', d.strip())
    if not m:
        raise SystemExit(f'unexpected date: {d!r}')
    return f'{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}'


def name(last, first):
    """'Brooks, Jr.' + 'Charlie' or 'Martinez' + 'Rogelio Jr.' to 'Charlie Brooks Jr.'"""
    suffix = ''
    last = last.strip().rstrip(',')
    first = first.strip().rstrip(',')
    for part in (last, first):
        m = re.search(r'[,\s]+(Jr|Sr|II|III|IV)\.?$', part, re.I)
        if m and m.group(1).lower() in SUFFIXES:
            suffix = m.group(1)
            suffix = suffix.upper() if suffix.lower() in ('ii', 'iii', 'iv') else suffix.capitalize() + '.'
    strip = lambda s: re.sub(r'[,\s]+(Jr|Sr|II|III|IV)\.?$', '', s, flags=re.I).strip()
    return ' '.join(x for x in (strip(first), strip(last), suffix) if x)


def updated(text):
    m = re.search(r'updated\s+([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})', text)
    if not m or m.group(1).lower() not in MONTHS:
        return None
    return f'{m.group(3)}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}'


def col(header, label):
    for i, h in enumerate(header):
        if h.lower().replace(' ', '') == label.lower().replace(' ', ''):
            return i
    raise SystemExit(f'column {label!r} not found in {header}')


def main():
    src_dir = sys.argv[1] if len(sys.argv) > 1 else None
    data = {'source': {k: BASE + v + '.html' for k, v in PAGES.items()}, 'updated': {},
            'fetched': datetime.date.today().isoformat()}
    for key, page in PAGES.items():
        text = get(page, src_dir)
        table = rows(text)
        if len(table) < 2 and key != 'scheduled':
            raise SystemExit(f'{page}: no table found')
        data['updated'][key] = updated(text)
        if not table:
            data[key] = []
            continue
        head, body = table[0], table[1:]
        ln, fn, num = col(head, 'Last Name'), col(head, 'First Name'), col(head, 'TDCJ #')
        county = col(head, 'County')
        out = []
        for r in body:
            if len(r) != len(head):
                raise SystemExit(f'{page}: row has {len(r)} cells, expected {len(head)}: {r}')
            x = {'name': name(r[ln], r[fn]), 'tdcj': r[num], 'county': r[county]}
            if key == 'onRow':
                x.update(received=iso(r[col(head, 'Date Received')]), offense=iso(r[col(head, 'Date of Offense')]),
                         gender=r[col(head, 'Gender')])
            elif key == 'executed':
                x.update(number=int(r[col(head, 'Execution')]), date=iso(r[col(head, 'Date')]),
                         age=int(r[col(head, 'Age')]))
            else:
                x.update(date=iso(r[col(head, 'Scheduled Execution')]), received=iso(r[col(head, 'Date Received')]))
            out.append(x)
        data[key] = out
    data['onRow'].sort(key=lambda x: (x['received'], x['name']))
    data['executed'].sort(key=lambda x: -x['number'])
    data['scheduled'].sort(key=lambda x: x['date'])
    numbers = [x['number'] for x in data['executed']]
    if numbers != list(range(len(numbers), 0, -1)):
        raise SystemExit('execution numbers are not a complete 1..n sequence')
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as f:
            old = json.load(f)
        for key in ('onRow', 'executed'):
            if len(data[key]) < 0.9 * len(old[key]):
                raise SystemExit(f'{key}: {len(data[key])} rows, was {len(old[key])}; not writing')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print(f'Texas roster: {len(data["onRow"])} on death row, {len(data["executed"])} executed, '
          f'{len(data["scheduled"])} scheduled; source pages updated {data["updated"]}')


if __name__ == '__main__':
    main()
