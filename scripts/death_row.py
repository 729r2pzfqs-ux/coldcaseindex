"""Death row section for /death-row/.

Data:   data/death-row.json   one object per person sentenced to death (schema in
                              docs/missing-persons-death-row-plan.md). Phase 1 holds only people
                              already documented in a serial killer profile or a case file, and
                              every fact in it is taken from that profile or case file.
Pages:  /death-row/                       hub
        /death-row/<jurisdiction>/        one page per state (and /federal/) with at least one entry
                                          (noindex below MIN_JURISDICTION entries)
        /death-row/lists/, lists/<slug>/  computed lists (noindex below MIN_LIST entries)

There are no per-person pages yet: each entry links to its serial killer profile or case file,
which holds the narrative and the sources. build.py calls init(build), then
load(cases, profiles) before case and state pages render, and write_all(pages) to write the
section. Nothing here fetches the network.
"""
import json
import os
from collections import defaultdict

B = None  # the build module, set by init()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_FILE = os.path.join(ROOT, 'data', 'death-row.json')
SECTION = 'death-row'
SECTION_LABEL = 'Death Row'
FEDERAL = 'Federal'

MIN_JURISDICTION = 3   # a state page is indexable from this many entries
MIN_LIST = 5
RESERVED = {'lists'}

STATUSES = ['On death row', 'Execution scheduled', 'Executed', 'Died on death row', 'Sentence commuted',
            'Death sentence overturned', 'Conviction overturned', 'Exonerated', 'Released']
STATUS_BADGE = {'On death row': 'badge-arrest', 'Execution scheduled': 'badge-unsolved', 'Executed': 'badge-neutral',
                'Died on death row': 'badge-neutral', 'Sentence commuted': 'badge-partial',
                'Death sentence overturned': 'badge-partial', 'Conviction overturned': 'badge-conviction',
                'Exonerated': 'badge-conviction', 'Released': 'badge-conviction'}
ON_ROW = {'On death row', 'Execution scheduled'}
ENDED = {'Sentence commuted', 'Death sentence overturned', 'Conviction overturned', 'Exonerated', 'Released'}
METHODS = ['Lethal injection', 'Electric chair', 'Hanging', 'Gas chamber', 'Firing squad', 'Nitrogen hypoxia']
REQUIRED = ['id', 'name', 'gender', 'jurisdiction', 'sentenced', 'status', 'statusDate', 'method', 'note',
            'profile', 'cases']

# Context shown on a jurisdiction's page. Each note carries its own source.
JURISDICTION_NOTES = {
    'California': ('California has not carried out an execution since 2006 and has had a moratorium on executions '
                   'since 2019. In November 2026 the governor announced a plan to commute every death sentence in the '
                   'state, 548 at the time, to life without parole; for prisoners with more than one felony conviction '
                   'that needs review by the California Supreme Court. Entries below stay listed as on death row until '
                   'a commutation is recorded.',
                   'https://krdo.com/news/2026/11/10/these-are-some-of-the-most-notorious-california-death-row-inmates-whose-sentences-could-be-commuted/',
                   'CNN, November 10, 2026'),
}

ENTRIES = []
BY_JUR = defaultdict(list)
BY_CASE = defaultdict(list)
BY_PROFILE = {}
ROSTER_DIR = os.path.join(ROOT, 'data', 'death-row-rosters')
ROSTERS = {}   # state name -> official roster (see scripts/fetch_texas_death_row.py)

MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
          'November', 'December']


def init(build):
    global B
    B = build


def e(x):
    return B.e(x)


def jur_slug(j):
    return B.slugify(j)


def jur_name(j):
    return 'the federal system' if j == FEDERAL else j


def fmt_date(d):
    """'1994', '1994-03' or '1994-03-09' to readable text."""
    if not d:
        return ''
    parts = d.split('-')
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return f'{MONTHS[int(parts[1]) - 1]} {parts[0]}'
    return f'{MONTHS[int(parts[1]) - 1]} {int(parts[2])}, {parts[0]}'


def year_of(d):
    return int(d[:4]) if d else None


# ─────────────────────────── data ───────────────────────────

def load(cases, profiles):
    """Read and validate data/death-row.json. Raises on a broken entry so a bad edit cannot ship."""
    global ENTRIES, BY_PROFILE
    with open(DATA_FILE, encoding='utf-8') as f:
        entries = json.load(f)
    case_ids = {c['id']: c for c in cases}
    prof_ids = {p['id']: p for p in profiles}
    BY_JUR.clear()
    BY_CASE.clear()
    BY_PROFILE = {}
    seen = set()
    for x in entries:
        missing = [k for k in REQUIRED if k not in x]
        if missing:
            raise ValueError(f'death-row: {x.get("id")} lacks {missing}')
        if x['id'] in seen:
            raise ValueError(f'death-row: duplicate id {x["id"]}')
        seen.add(x['id'])
        if x['status'] not in STATUSES:
            raise ValueError(f'death-row: {x["id"]} status {x["status"]!r}')
        if x['method'] is not None and x['method'] not in METHODS:
            raise ValueError(f'death-row: {x["id"]} method {x["method"]!r}')
        if x['jurisdiction'] != FEDERAL and x['jurisdiction'] not in B.viz.STATE_ABBR:
            raise ValueError(f'death-row: {x["id"]} jurisdiction {x["jurisdiction"]!r}')
        if (x['status'] == 'Executed') != bool(x['method']):
            raise ValueError(f'death-row: {x["id"]} needs a method exactly when the status is Executed')
        if x['profile'] and x['profile'] not in prof_ids:
            raise ValueError(f'death-row: {x["id"]} links to missing profile {x["profile"]}')
        linked = list(x['cases'])
        if x['profile']:
            linked += [c for c in prof_ids[x['profile']]['cases'] if c not in linked]
        for cid in linked:
            if cid not in case_ids:
                raise ValueError(f'death-row: {x["id"]} links to missing case {cid}')
        if not x['profile'] and not linked:
            raise ValueError(f'death-row: {x["id"]} has neither a profile nor a case file')
        x['_cases'] = linked
        x['_path'] = f'serial-killers/{x["profile"]}/' if x['profile'] else f'cases/{linked[0]}/'
        x['_url'] = f'{B.BASE_URL}/{x["_path"]}'
        x['_kind'] = 'Profile' if x['profile'] else 'Case file'
        x['_on'] = x['status'] in ON_ROW
        x['_ended'] = x['status'] in ENDED
        x['_sy'] = year_of(x['sentenced'])
        x['_dy'] = year_of(x['statusDate'])
        BY_JUR[x['jurisdiction']].append(x)
        for cid in linked:
            BY_CASE[cid].append(x)
        if x['profile']:
            BY_PROFILE[x['profile']] = x
    ENTRIES = sorted(entries, key=lambda x: x['name'].split()[-1])
    load_rosters()
    return ENTRIES


def load_rosters():
    """Official state rosters in data/death-row-rosters/<state-slug>.json, one file per state."""
    ROSTERS.clear()
    if not os.path.isdir(ROSTER_DIR):
        return
    by_slug = {jur_slug(s): s for s in B.viz.STATE_ABBR}
    for fn in sorted(os.listdir(ROSTER_DIR)):
        if not fn.endswith('.json'):
            continue
        state = by_slug.get(fn[:-5])
        if not state:
            raise ValueError(f'death-row roster: {fn} is not named after a state')
        with open(os.path.join(ROSTER_DIR, fn), encoding='utf-8') as f:
            r = json.load(f)
        for key in ('onRow', 'executed', 'scheduled', 'source', 'updated'):
            if key not in r:
                raise ValueError(f'death-row roster: {fn} lacks {key}')
        if not r['onRow'] or not r['executed']:
            raise ValueError(f'death-row roster: {fn} is empty')
        if state not in BY_JUR:
            raise ValueError(f'death-row roster: {state} has no entry in death-row.json')
        r['_links'] = {x['tdcj']: x['_path'] for x in BY_JUR[state] if x.get('tdcj')}
        numbers = {x['tdcj'] for k in ('onRow', 'executed') for x in r[k]}
        for num in r['_links']:
            if num not in numbers:
                raise ValueError(f'death-row roster: {state} number {num} in death-row.json is not on the roster')
        ROSTERS[state] = r


def by_status_date(entries, newest=True):
    return sorted(entries, key=lambda x: (x['statusDate'] or '', x['name']), reverse=newest)


def by_sentence(entries):
    return sorted(entries, key=lambda x: (x['sentenced'] or '9999', x['name']))


def badge(x, small=False):
    style = ' style="font-size:11px;"' if small else ''
    return f'<span class="badge {STATUS_BADGE[x["status"]]}"{style}>{e(x["status"])}</span>'


def status_line(x):
    """One short factual phrase for tables: what happened and when."""
    d = fmt_date(x['statusDate'])
    if x['status'] == 'Executed':
        return f'{d}, {x["method"].lower()}'
    return d


def card(x, prefix):
    year = x['_dy'] if not x['_on'] else (x['_sy'] or '')
    method = f'<span class="case-tag">{e(x["method"])}</span>' if x['method'] else ''
    sent = f'<span class="case-tag">Sentenced {x["_sy"]}</span>' if x['_sy'] else ''
    return f'''<a href="{prefix}{x['_path']}" class="case-card">
        <div class="case-card-header">
          {badge(x)}
          <span class="case-card-year">{year or ''}</span>
        </div>
        <h3 class="case-card-name">{e(x['name'])}</h3>
        <p class="case-card-summary">{e(B.fit(x['note'] or '', 230))}</p>
        <div class="case-card-tags">
          <span class="case-tag">{e(x['jurisdiction'])}</span>
          {sent}
          {method}
        </div>
      </a>'''


def table(entries, prefix, caption='', show_jur=True):
    rows = []
    for x in entries:
        cells = [f'<a href="{prefix}{x["_path"]}">{e(x["name"])}</a>']
        if show_jur:
            cells.append(f'<a href="{prefix}{SECTION}/{jur_slug(x["jurisdiction"])}/">{e(x["jurisdiction"])}</a>')
        cells += [fmt_date(x['sentenced']) or 'Not recorded', badge(x, small=True), e(status_line(x))]
        rows.append(cells)
    headers = ['Name'] + (['Jurisdiction'] if show_jur else []) + ['Sentenced to death', 'Status', 'Date and method']
    return '<div data-mediavine-no-ads>' + B.data_table(headers, rows, caption=e(caption)) + '</div>'


def tile_figure(prefix):
    counts = {j: len(v) for j, v in BY_JUR.items() if j != FEDERAL}
    bins = [1, 3, 6, 10, 10 ** 6]
    fills = {}
    for s, n in counts.items():
        i = next(k for k, b in enumerate(bins) if n <= b)
        fills[B.viz.STATE_ABBR[s]] = (B.viz.SEQ_RAMP[i], B.viz.SEQ_INK[i])
    tips = {B.viz.STATE_ABBR[s]: f'{s}: {B.plural(n, "person", "people")}' for s, n in counts.items()}
    links = {B.viz.STATE_ABBR[s]: f'{prefix}{SECTION}/{jur_slug(s)}/' for s in counts}
    W, H, tiles = B.viz.tile_map(fills=fills, links=links, tips=tips)
    legend = ''.join(f'<li><span class="swatch" style="background:{B.viz.SEQ_RAMP[i]}"></span>{lab}</li>'
                     for i, lab in enumerate(['1', '2 to 3', '4 to 6', '7 to 10', 'More than 10']))
    return f'''<figure class="viz" data-mediavine-no-ads>
        <div class="viz-title">Documented death sentences by state</div>
        <div class="viz-sub">Darker tiles hold more people in this index. It reflects the cases the site has documented, not the size of each state's death row. Select a state to open its page.</div>
        <svg viewBox="0 0 {W} {H}" role="img" aria-label="Tile map of US states shaded by number of documented death sentences" xmlns="http://www.w3.org/2000/svg">{tiles}</svg>
        <ul class="viz-legend">{legend}</ul>
      </figure>'''


def jur_chips(prefix, current=None):
    items = sorted(BY_JUR.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    return ''.join(f'<a class="breakdown-chip" href="{prefix}{SECTION}/{jur_slug(j)}/"><strong>{len(v)}</strong> {e(j)}</a>'
                   for j, v in items if j != current)


def section_links(prefix, current=None):
    links = [('', 'All death row records'), ('lists/', 'Lists')]
    out = ''.join(f'<a href="{prefix}{SECTION}/{path}">{e(label)}</a>' for path, label in links if path != current)
    return out + f'<a href="{prefix}serial-killers/">Serial killers</a><a href="{prefix}watch/">Cases to watch</a>'


def crumbs(prefix, trail):
    items = [('Home', ''), (SECTION_LABEL, f'{SECTION}/')] + [
        (label, None if path is None else f'{SECTION}/{path}') for label, path in trail]
    return B.breadcrumb_html(items, prefix)


def crumbs_ld(trail):
    items = [('Home', f'{B.BASE_URL}/'), (SECTION_LABEL, f'{B.BASE_URL}/{SECTION}/')] + [
        (label, f'{B.BASE_URL}/{SECTION}/{path}') for label, path in trail]
    return B.breadcrumb_ld(items)


def collection_ld(name, desc, url, entries=None):
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": name,
          "description": desc, "url": url, "inLanguage": "en-US",
          "isPartOf": {"@type": "WebSite", "name": B.SITE, "url": f"{B.BASE_URL}/"}}
    if entries:
        ld["mainEntity"] = {"@type": "ItemList", "numberOfItems": len(entries),
                            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": x['name'],
                                                 "url": x['_url']} for i, x in enumerate(entries)]}
    return ld


def first_fit(*options, limit=158, floor=120):
    opts = [' '.join(o.split()) for o in options]
    for o in opts:
        if floor <= len(o) <= limit:
            return o
    fitting = [o for o in opts if len(o) <= limit]
    return max(fitting, key=len) if fitting else B.fit(opts[0], limit)


def method_html():
    return f'''<div class="how-to-help">
        <h2 class="how-to-help-heading">What this section covers</h2>
        <p class="how-to-help-text">It lists people sentenced to death whose crimes are already documented on {B.SITE}, in a serial killer profile or a case file. Every date and outcome here comes from that profile or case file, which carries the full account and its sources. It is not a roster of everyone on death row: state corrections departments publish those. A death sentence that was overturned, commuted or ended in an exoneration is recorded as such.</p>
        <p class="how-to-help-note">Corrections, including requests from victims' families: <a href="mailto:{B.CONTACT}">{B.CONTACT}</a>.</p>
      </div>'''


# ─────────────────────────── lists ───────────────────────────

LISTS = [
    ('executed', 'Executions', 'Executions: People Put to Death, Newest First',
     'People in this index whose death sentence was carried out, with the date, the method and the '
     'jurisdiction. Newest first.',
     lambda x: x['status'] == 'Executed', by_status_date),
    ('on-death-row', 'On Death Row Now', 'People Currently on Death Row',
     'People in this index who are under a death sentence today, in order of the year they were '
     'sentenced. Status follows the linked profile or case file.',
     lambda x: x['_on'], by_sentence),
    ('died-on-death-row', 'Died on Death Row', 'People Who Died on Death Row',
     'People who died under a death sentence before it was carried out, from illness, suicide or '
     'other causes recorded by the sources.',
     lambda x: x['status'] == 'Died on death row', by_status_date),
    ('overturned-or-commuted', 'Death Sentences Overturned or Commuted', 'Death Sentences Overturned or Commuted',
     'Death sentences that did not stand: commuted by a governor or by a change in the law, reduced '
     'or set aside on appeal, or ended by an overturned conviction or an exoneration.',
     lambda x: x['_ended'], by_sentence),
    ('women', 'Women Sentenced to Death', 'Women Sentenced to Death',
     'Women in this index who received a death sentence, with what became of each sentence.',
     lambda x: x['gender'] == 'Female', by_sentence),
]


def list_entries():
    return {slug: order([x for x in ENTRIES if keep(x)]) for slug, _t, _h, _i, keep, order in LISTS}


# ─────────────────────────── renderers ───────────────────────────

def render_hub():
    prefix = '../'
    url = f'{B.BASE_URL}/{SECTION}/'
    n = len(ENTRIES)
    executed = [x for x in ENTRIES if x['status'] == 'Executed']
    on_row = by_sentence([x for x in ENTRIES if x['_on']])
    died = sum(1 for x in ENTRIES if x['status'] == 'Died on death row')
    ended = sum(1 for x in ENTRIES if x['_ended'])
    lists = list_entries()
    recent = by_status_date(executed)[:12]
    list_cards = ''.join(f'''<a href="./lists/{slug}/" class="state-card">
          <div class="state-card-header"><span class="state-name">{e(title)}</span><span class="state-count-badge">{len(lists[slug])}</span></div>
          <div class="state-card-meta">{e(B.fit(intro, 120))}</div>
        </a>''' for slug, title, _h, intro, _k, _o in LISTS)
    title = 'Death Row and Executions: Documented Cases by State'
    desc = first_fit(f'{n} people sentenced to death in {len(BY_JUR)} US jurisdictions: {len(executed)} executed, '
                     f'{len(on_row)} on death row now, {died} who died there and {ended} whose sentences were '
                     f'overturned or commuted. Dates, methods and case files.',
                     f'{n} people sentenced to death in {len(BY_JUR)} US jurisdictions: {len(executed)} executed, '
                     f'{len(on_row)} on death row now. Dates, methods and linked case files.')
    body = f'''
  <section class="section">
    <div class="section-inner">
      {B.breadcrumb_html([('Home', ''), (SECTION_LABEL, None)], prefix)}
      <h1 class="section-heading">{e(title)}</h1>
      <p class="section-subtext">People sentenced to death for crimes documented in this index: when each was sentenced, where, and what became of the sentence. Each name links to the profile or case file with the full account and its sources. The section records outcomes only and takes no position on the death penalty.</p>
      {B.stat_row([(n, 'people sentenced to death'), (len(executed), 'executed'), (len(on_row), 'on death row now'), (died, 'died on death row'), (ended, 'overturned or commuted')])}

      <h2 class="sub-heading">By state</h2>
      {tile_figure(prefix)}
      <div class="breakdown-row">{jur_chips(prefix)}</div>

      <h2 class="sub-heading">On death row now</h2>
      <p class="section-subtext">People in this index who are under a death sentence today, oldest sentence first.</p>
      {table(on_row, prefix, caption='People currently under a death sentence')}

      <h2 class="sub-heading">Most recent executions</h2>
      <div class="cases-grid">{''.join(card(x, prefix) for x in recent)}</div>
      <a href="./lists/executed/" class="all-state-link">All {len(executed)} executions &rarr;</a>

      <h2 class="sub-heading">Lists</h2>
      <div class="states-grid">{list_cards}</div>

      {roster_hub_html()}

      {method_html()}
    </div>
  </section>
'''
    schema = [B.breadcrumb_ld([('Home', f'{B.BASE_URL}/'), (SECTION_LABEL, url)]),
              collection_ld(title, desc, url, on_row + recent)]
    return lambda p, m: B.page(title=title, desc=desc, canonical=url, prefix=prefix, body=body, schema=schema)


def render_jurisdiction(j, entries, case_regions, sk_states):
    prefix = '../../'
    slug = jur_slug(j)
    url = f'{B.BASE_URL}/{SECTION}/{slug}/'
    n = len(entries)
    indexable = n >= MIN_JURISDICTION
    on_row = by_sentence([x for x in entries if x['_on']])
    executed = by_status_date([x for x in entries if x['status'] == 'Executed'])
    died = by_status_date([x for x in entries if x['status'] == 'Died on death row'])
    ended = by_sentence([x for x in entries if x['_ended']])
    federal = j == FEDERAL
    h1 = 'Federal Death Row and Executions' if federal else f'{j} Death Row and Executions'
    title = next(t for t in (f'{h1}: {B.plural(n, "Case")}', h1, f'{j} Death Row | {B.SITE}') if len(t) <= 60)
    roster = ROSTERS.get(j)
    if roster:
        indexable = True
        title = f'{j} Death Row: {len(roster["onRow"])} Inmates, {len(roster["executed"])} Executions'
    ordered = on_row + executed + died + ended
    names = ', '.join(x['name'] for x in (executed + on_row + died + ended)[:3])
    where = 'in federal court' if federal else f'in {j}'
    lead = (f'{B.plural(n, "person", "people")} sentenced to death {where} in this index: {len(executed)} executed, '
            f'{len(on_row)} on death row now.')
    desc = first_fit(f'{lead} Includes {names}. Sentence dates, methods and linked case files.',
                     f'{lead} Includes {names}.',
                     f'{lead} Sentence dates, execution dates and methods, with linked case files and sources.')
    if roster:
        desc = roster_desc(j, roster)
    parts = []
    if executed:
        last = executed[0]
        parts.append(f'{len(executed)} {"was executed," if len(executed) == 1 else "were executed, most recently"} '
                     f'<a href="{prefix}{last["_path"]}">{e(last["name"])}</a> on {fmt_date(last["statusDate"])}')
    if on_row:
        parts.append(f'{len(on_row)} {"is" if len(on_row) == 1 else "are"} under a death sentence today')
    if died:
        parts.append(f'{len(died)} died on death row')
    if ended:
        parts.append(f'{len(ended)} had the sentence overturned or commuted')
    intro = (f'{B.SITE} documents {B.plural(n, "person", "people")} sentenced to death {where}. '
             + ('; '.join(parts) + '. ' if parts else '')
             + ('These are the cases with a full profile or case file here; the complete state roster is '
                'linked above.' if roster else
                'This page covers the cases the index has documented; it is not the official roster.'))
    note_html = ''
    if j in JURISDICTION_NOTES:
        text, src, label = JURISDICTION_NOTES[j]
        note_html = (f'<p class="case-summary">{e(text)} <a href="{e(src)}" target="_blank" '
                     f'rel="noopener noreferrer nofollow">({e(label)})</a></p>')

    def block(heading, sub, items):
        if not items:
            return ''
        return f'''<h2 class="sub-heading">{heading} ({len(items)})</h2>
      {f'<p class="section-subtext">{sub}</p>' if sub else ''}
      <div class="cases-grid">{''.join(card(x, prefix) for x in items)}</div>'''
    locator = ''
    if not federal:
        links = {B.viz.STATE_ABBR[s]: f'../{jur_slug(s)}/' for s in BY_JUR if s != FEDERAL}
        locator = f'''<div class="case-visuals" style="margin-top:var(--space-6)"><div></div><figure class="viz locator" data-mediavine-no-ads>
        <div class="viz-title">{e(j)}</div>
        <div class="viz-sub">Select another state to see its death row records.</div>
        {B.viz.locator_map(j, links)}
      </figure></div>'''
    more = ''
    if not federal:
        if j in case_regions:
            more += f'<a href="{prefix}states/{slug}/">All {e(j)} cold cases</a>'
        if j in sk_states:
            more += f'<a href="{prefix}serial-killers/{slug}/">{e(j)} serial killers</a>'
    site_stats = B.stat_row([(n, 'sentenced to death'), (len(executed), 'executed'), (len(on_row), 'on death row now'),
                             (len(died), 'died on death row'), (len(ended), 'overturned or commuted')])
    body = f'''
  <section class="section">
    <div class="section-inner">
      {crumbs(prefix, [(j, None)])}
      <h1 class="section-heading">{e(h1)}</h1>
      {'' if roster else f'<p class="section-subtext">{intro}</p>{site_stats}'}
      {note_html}
      {roster_block(j, roster, prefix) if roster else ''}
      {locator}
      {f'<h2 class="sub-heading">Cases documented on this site</h2><p class="section-subtext">{intro}</p>{site_stats}' if roster else ''}
      {block('On death row now', 'Under a death sentence today, oldest sentence first.', on_row)}
      {block('Executed', 'Newest first.', executed)}
      {block('Died on death row', '', died)}
      {block('Sentence overturned or commuted', 'Death sentences that did not stand. The card says how each one ended.', ended)}
      <h2 class="sub-heading">At a glance</h2>
      {table(ordered, prefix, caption=f'Death sentences {where} documented in this index', show_jur=False)}
      {method_html()}
      <h2 class="sub-heading">More</h2>
      <div class="hub-links">{more}{section_links(prefix)}</div>
      <h2 class="sub-heading">Other jurisdictions</h2>
      <div class="breakdown-row">{jur_chips(prefix, current=j)}</div>
    </div>
  </section>
'''
    schema = [crumbs_ld([(j, f'{slug}/')]), collection_ld(h1, desc, url, ordered)]
    return (lambda p, m: B.page(title=title, desc=desc, canonical=url, prefix=prefix, body=body, schema=schema,
                                robots=None if indexable else 'noindex,follow')), indexable


def render_list(slug, title, h1, intro, entries):
    prefix = '../../../'
    url = f'{B.BASE_URL}/{SECTION}/lists/{slug}/'
    n = len(entries)
    indexable = n >= MIN_LIST
    names = ', '.join(x['name'] for x in entries[:3])
    desc = (first_fit(f'{B.plural(n, "person", "people")} on this list, including {names}. {intro}',
                      f'{B.plural(n, "person", "people")} on this list, including {names}. Sentence dates, outcomes '
                      f'and linked case files for each.',
                      f'{B.plural(n, "person", "people")} on this list, including {names}, with dates and sources.')
            if n else B.fit(f'{title}: {intro}', 158))
    answer = (f'{B.SITE} currently lists {B.plural(n, "person", "people")} in this group, out of {len(ENTRIES)} '
              f'documented death sentences. The list is computed from the data on every build.' if n else
              'No entry meets this definition yet. The list is computed from the data on every build.')
    others = ''.join(f'<a href="../{s}/">{e(t)}</a>' for s, t, *_ in LISTS if s != slug)
    main = (f'''{table(entries, prefix, caption=h1)}
      <h2 class="sub-heading">Records</h2>
      <div class="cases-grid">{''.join(card(x, prefix) for x in entries)}</div>''' if n else '')
    body = f'''
  <section class="section">
    <div class="section-inner">
      {crumbs(prefix, [('Lists', 'lists/'), (title, None)])}
      <h1 class="section-heading">{e(h1)}</h1>
      <p class="section-subtext">{e(intro)}</p>
      <p class="case-summary">{e(answer)}</p>
      {main}
      {method_html()}
      <h2 class="sub-heading">Other lists</h2>
      <div class="hub-links">{others}<a href="../">All lists</a>{section_links(prefix, 'lists/')}</div>
    </div>
  </section>
'''
    schema = [crumbs_ld([('Lists', 'lists/'), (title, f'lists/{slug}/')]), collection_ld(h1, desc, url, entries)]
    page_title = next(t for t in (h1, f'{title} | {B.SITE}', title) if len(t) <= 60)
    return (lambda p, m: B.page(title=page_title, desc=desc, canonical=url, prefix=prefix, body=body, schema=schema,
                                robots=None if indexable else 'noindex,follow')), indexable


def render_lists_index(lists):
    prefix = '../../'
    url = f'{B.BASE_URL}/{SECTION}/lists/'
    cards = ''.join(f'''<a href="./{slug}/" class="state-card">
          <div class="state-card-header"><span class="state-name">{e(title)}</span><span class="state-count-badge">{len(lists[slug])}</span></div>
          <div class="state-card-meta">{e(B.fit(intro, 140))}</div>
        </a>''' for slug, title, _h, intro, _k, _o in LISTS)
    desc = B.fit(f'{len(LISTS)} lists computed from {len(ENTRIES)} documented death sentences: executions, people on '
                 f'death row now, deaths on death row, sentences overturned or commuted, and women sentenced to death.', 158)
    body = f'''
  <section class="section">
    <div class="section-inner">
      {crumbs(prefix, [('Lists', None)])}
      <h1 class="section-heading">Death Row Lists</h1>
      <p class="section-subtext">Each list is computed from the data on every build, using the definition stated at the top of the list.</p>
      <div class="states-grid" style="margin-top:var(--space-8)">{cards}</div>
      <h2 class="sub-heading">More</h2>
      <div class="hub-links">{section_links(prefix, 'lists/')}</div>
    </div>
  </section>
'''
    schema = [crumbs_ld([('Lists', 'lists/')]), collection_ld('Death row lists', desc, url)]
    return lambda p, m: B.page(title=f'Death Row Lists | {B.SITE}', desc=desc, canonical=url, prefix=prefix,
                               body=body, schema=schema)


# ─────────────────────────── official state rosters ───────────────────────────

def roster_name(r, x, prefix):
    path = r['_links'].get(x['tdcj'])
    return f'<a href="{prefix}{path}">{e(x["name"])}</a>' if path else e(x['name'])


def roster_source(r, keys):
    labels = {'onRow': 'current death row', 'executed': 'executions', 'scheduled': 'scheduled executions'}
    links = ', '.join(f'<a href="{e(r["source"][k])}" target="_blank" rel="noopener noreferrer nofollow">{labels[k]}</a>'
                      + (f' (updated {fmt_date(r["updated"][k])})' if r['updated'].get(k) else '') for k in keys)
    return (f'<p class="section-subtext">Source: Texas Department of Criminal Justice, {links}. '
            f'Read on {fmt_date(r["fetched"])}. The department\'s pages are the record; this copy can lag behind them.</p>')


def roster_desc(j, r):
    last = r['executed'][0]
    lead = (f'{j} death row holds {len(r["onRow"])} people and the state has carried out '
            f'{len(r["executed"])} executions since {r["executed"][-1]["date"][:4]}.')
    sched = (f' {B.plural(len(r["scheduled"]), "execution is", "executions are")} scheduled.'
             if r['scheduled'] else '')
    return first_fit(f'{lead}{sched} Full roster, dates and counties, from state records.',
                     f'{lead} Full roster, execution dates and counties, from state records.',
                     f'{lead}{sched}')


def scheduled_table(r, prefix):
    rows = [[roster_name(r, x, prefix), fmt_date(x['date']), e(x['county']), fmt_date(x['received'])]
            for x in r['scheduled']]
    return ('<div data-mediavine-no-ads>'
            + B.data_table(['Name', 'Execution date', 'County', 'On death row since'], rows,
                           caption='Scheduled executions. Dates are often stayed or withdrawn.') + '</div>')


def roster_block(j, r, prefix):
    last = r['executed'][0]
    women = sum(1 for x in r['onRow'] if x['gender'] == 'F')
    sched = (f'<h2 class="sub-heading">Scheduled executions in {e(j)}</h2>{scheduled_table(r, prefix)}'
             if r['scheduled'] else f'<p class="section-subtext">No executions are scheduled in {e(j)}.</p>')
    return f'''<p class="section-subtext">{e(j)} holds {len(r['onRow'])} people under a death sentence, {women} of them women. The state has carried out {len(r['executed'])} executions since {fmt_date(r['executed'][-1]['date'])}, the most recent on {fmt_date(last['date'])} ({e(last['name'])}, {e(last['county'])} County).</p>
      {B.stat_row([(len(r['onRow']), 'on death row'), (len(r['executed']), f'executions since {r["executed"][-1]["date"][:4]}'), (len(r['scheduled']), 'scheduled executions'), (women, 'women on death row')])}
      <div class="hub-links"><a href="./inmates/">All {len(r['onRow'])} people on {e(j)} death row</a><a href="./executions/">All {len(r['executed'])} {e(j)} executions</a></div>
      {sched}
      {roster_source(r, ['onRow', 'executed', 'scheduled'])}'''


def roster_hub_html():
    if not ROSTERS:
        return ''
    cards = ''
    for j, r in sorted(ROSTERS.items()):
        slug = jur_slug(j)
        cards += f'''<a href="./{slug}/inmates/" class="state-card">
          <div class="state-card-header"><span class="state-name">{e(j)} death row</span><span class="state-count-badge">{len(r['onRow'])}</span></div>
          <div class="state-card-meta">Everyone under a death sentence in {e(j)}, with county and dates.</div>
        </a><a href="./{slug}/executions/" class="state-card">
          <div class="state-card-header"><span class="state-name">{e(j)} executions</span><span class="state-count-badge">{len(r['executed'])}</span></div>
          <div class="state-card-meta">Every execution since {r['executed'][-1]['date'][:4]}, newest first{f", and {B.plural(len(r['scheduled']), 'scheduled date')}" if r['scheduled'] else ''}.</div>
        </a>'''
    return f'''<h2 class="sub-heading">Full state rosters</h2>
      <p class="section-subtext">Complete lists from state corrections records, beyond the cases this index has written up.</p>
      <div class="states-grid">{cards}</div>'''


def render_roster_page(j, r, kind):
    prefix = '../../../'
    slug = jur_slug(j)
    sub = 'inmates' if kind == 'onRow' else 'executions'
    url = f'{B.BASE_URL}/{SECTION}/{slug}/{sub}/'
    rows_in = r[kind]
    n = len(rows_in)
    by_county = defaultdict(int)
    for x in rows_in:
        by_county[x['county']] += 1
    top = sorted(by_county.items(), key=lambda kv: (-kv[1], kv[0]))
    county_txt = ', '.join(f'{c} ({k})' for c, k in top[:5])
    if kind == 'onRow':
        h1 = f'{j} Death Row Inmates'
        title = f'{j} Death Row Inmates: All {n} People, by Date'
        oldest = rows_in[0]
        women = sum(1 for x in rows_in if x['gender'] == 'F')
        desc = first_fit(f'All {n} people on {j} death row, with county, date of offense and date received. '
                         f'The longest-held arrived in {oldest["received"][:4]}. From state records.',
                         f'All {n} people on {j} death row, with county, date of offense and date received, '
                         f'from state corrections records.')
        intro = (f'{n} people are under a death sentence in {e(j)}, {women} of them women. They are listed by the date '
                 f'they arrived on death row, longest-held first: {e(oldest["name"])} has been there since '
                 f'{fmt_date(oldest["received"])}. The counties that sent the most are {e(county_txt)}.')
        stats = [(n, 'on death row'), (women, 'women'), (len(by_county), 'counties'),
                 (oldest['received'][:4], 'longest-held arrived')]
        headers = ['Name', 'State number', 'On death row since', 'County', 'Date of offense']
        rows = [[roster_name(r, x, prefix), e(x['tdcj']), fmt_date(x['received']), e(x['county']),
                 fmt_date(x['offense'])] for x in rows_in]
        caption = f'People on {j} death row, longest-held first'
        extra = ''
        if r['scheduled']:
            extra = f'<h2 class="sub-heading">Scheduled executions</h2>{scheduled_table(r, prefix)}'
        other = f'<a href="../executions/">All {len(r["executed"])} {e(j)} executions</a>'
        keys = ['onRow', 'scheduled']
    else:
        h1 = f'{j} Executions'
        first, last = rows_in[-1], rows_in[0]
        title = f'{j} Executions: All {n} Since {first["date"][:4]}, by Date'
        by_year = defaultdict(int)
        for x in rows_in:
            by_year[x['date'][:4]] += 1
        peak = max(by_year.items(), key=lambda kv: (kv[1], kv[0]))
        desc = first_fit(f'All {n} executions in {j} since {first["date"][:4]}, newest first: name, date, age and '
                         f'county. The most recent was on {fmt_date(last["date"])}.',
                         f'All {n} executions in {j} since {first["date"][:4]}, newest first, with name, date, age '
                         f'and county of conviction.')
        intro = (f'{e(j)} has carried out {n} executions since {fmt_date(first["date"])}, when {e(first["name"])} became '
                 f'the first person in the United States put to death by lethal injection. The most recent was '
                 f'{e(last["name"])} on {fmt_date(last["date"])}. The busiest year was {peak[0]}, with {peak[1]}. '
                 f'The counties with the most are {e(county_txt)}.') if j == 'Texas' else (
                 f'{e(j)} has carried out {n} executions since {fmt_date(first["date"])}. The most recent was '
                 f'{e(last["name"])} on {fmt_date(last["date"])}. The busiest year was {peak[0]}, with {peak[1]}.')
        this_year = by_year.get(str(B.TODAY.year), 0)
        stats = [(n, f'executions since {first["date"][:4]}'), (this_year, f'in {B.TODAY.year}'),
                 (peak[1], f'in {peak[0]}, the busiest year'), (top[0][1], f'from {top[0][0]} County')]
        headers = ['Name', 'Number', 'Date', 'Age', 'County']
        rows = [[roster_name(r, x, prefix), str(x['number']), fmt_date(x['date']), str(x['age']), e(x['county'])]
                for x in rows_in]
        caption = f'Executions in {j}, newest first'
        years = sorted(by_year.items(), reverse=True)
        extra = ('<h2 class="sub-heading">Executions by year</h2><div class="breakdown-row">'
                 + ''.join(f'<span class="breakdown-chip"><strong>{k}</strong> {y}</span>' for y, k in years)
                 + '</div>')
        other = f'<a href="../inmates/">All {len(r["onRow"])} people on {e(j)} death row</a>'
        keys = ['executed']
    assert len(title) <= 60, title
    linked = sum(1 for x in rows_in if x['tdcj'] in r['_links'])
    link_note = (f' {B.plural(linked, "name links", "names link")} to a full profile or case file on this site.'
                 if linked else '')
    body = f'''
  <section class="section">
    <div class="section-inner">
      {crumbs(prefix, [(j, f'{slug}/'), ('Inmates' if kind == 'onRow' else 'Executions', None)])}
      <h1 class="section-heading">{e(h1)}</h1>
      <p class="section-subtext">{intro}{link_note}</p>
      {B.stat_row(stats)}
      {extra if kind == 'onRow' else ''}
      <h2 class="sub-heading">{'Everyone on death row' if kind == 'onRow' else 'Every execution'}</h2>
      <div data-mediavine-no-ads>{B.data_table(headers, rows, caption=e(caption))}</div>
      {roster_source(r, keys)}
      {extra if kind != 'onRow' else ''}
      <h2 class="sub-heading">More</h2>
      <div class="hub-links"><a href="../">{e(j)} death row overview</a>{other}{section_links(prefix)}</div>
    </div>
  </section>
'''
    schema = [crumbs_ld([(j, f'{slug}/'), ('Inmates' if kind == 'onRow' else 'Executions', f'{slug}/{sub}/')]),
              collection_ld(h1, desc, url)]
    return lambda p, m: B.page(title=title, desc=desc, canonical=url, prefix=prefix, body=body, schema=schema)


def case_links(c, prefix):
    """Links for a case page whose record includes a death sentence."""
    out = ''
    for j in sorted({x['jurisdiction'] for x in BY_CASE.get(c['id'], [])}):
        label = 'Federal death row records' if j == FEDERAL else f'{j} death row records'
        out += f'<a href="{prefix}{SECTION}/{jur_slug(j)}/">{e(label)}</a>'
    return out


def write_all(pages, cases, sk_states):
    """Write every page of the section. Returns a summary string."""
    case_regions = {c['_region'] for c in cases}
    pages.write(f'{SECTION}/index.html', render_hub(), True, '0.8')
    live = set(RESERVED)
    n_index = 0
    for j in sorted(BY_JUR):
        render, indexable = render_jurisdiction(j, BY_JUR[j], case_regions, sk_states)
        pages.write(f'{SECTION}/{jur_slug(j)}/index.html', render, indexable, '0.7')
        live.add(jur_slug(j))
        n_index += indexable
        if j in ROSTERS:
            pages.write(f'{SECTION}/{jur_slug(j)}/inmates/index.html', render_roster_page(j, ROSTERS[j], 'onRow'),
                        True, '0.8')
            pages.write(f'{SECTION}/{jur_slug(j)}/executions/index.html',
                        render_roster_page(j, ROSTERS[j], 'executed'), True, '0.8')
    lists = list_entries()
    live_lists = set()
    for slug, title, h1, intro, _k, _o in LISTS:
        render, indexable = render_list(slug, title, h1, intro, lists[slug])
        pages.write(f'{SECTION}/lists/{slug}/index.html', render, indexable, '0.6')
        live_lists.add(slug)
    pages.write(f'{SECTION}/lists/index.html', render_lists_index(lists), True, '0.6')
    stubs = 0
    for base, keep, target in ((os.path.join(ROOT, SECTION), live, f'{B.BASE_URL}/{SECTION}/'),
                               (os.path.join(ROOT, SECTION, 'lists'), live_lists, f'{B.BASE_URL}/{SECTION}/lists/')):
        for d in sorted(os.listdir(base)):
            if os.path.isdir(os.path.join(base, d)) and d not in keep:
                with open(os.path.join(base, d, 'index.html'), 'w', encoding='utf-8') as f:
                    f.write(B.redirect_stub(target))
                stubs += 1
    return (f'Death row: {len(ENTRIES)} entries, {len(BY_JUR)} jurisdiction pages ({n_index} indexable), '
            f'{len(LISTS)} lists, {len(ROSTERS)} state rosters, {stubs} redirect stubs')
