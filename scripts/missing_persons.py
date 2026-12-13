"""Missing persons section for /missing-persons/.

Data:   data/cases.json, cases of type `Missing Person` (no separate data file)
Pages:  /missing-persons/                       hub
        /missing-persons/<state>/               one page per US state with at least one case
                                                (noindex below MIN_STATE cases)
        /missing-persons/lists/, lists/<slug>/  computed lists (noindex below MIN_LIST entries)

build.py calls init(build) once, then load(cases) before case and state pages render (so they
can link into the section) and write_all(pages) to write it. Everything here renders with the
helpers in build.py; nothing fetches the network. The plan is in docs/missing-persons-death-row-plan.md.
"""
import os
from collections import defaultdict

B = None  # the build module, set by init()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECTION = 'missing-persons'
SECTION_LABEL = 'Missing Persons'
NAV_LABEL = 'Missing Persons'
CASE_TYPE = 'Missing Person'

MIN_STATE = 3      # a state page is indexable from this many cases
MIN_LIST = 5       # a list is indexable from this many entries
FEATURED_N = 12
LONG_YEARS = 40    # "longest missing" list: unsolved for at least this many years
RESERVED = {'lists'}

# Tags that mark a disappearance in a park, on a trail, at a campground or in open country.
WILDERNESS_TAGS = {'national park', 'wilderness disappearance', 'great smoky mountains', 'hiker',
                   'hiking', 'campground', 'desert', 'national forest'}
# Cases whose record describes such a setting but which carry none of the tags above. New cases
# should be tagged `wilderness disappearance` instead of being added here.
WILDERNESS_IDS = {'daniel-barter', 'amy-bechtel', 'leichner-nater-1966', 'kurt-newton-1975',
                  'barbara-bolick-2007'}
STUDENT_TAGS = {'college student', 'student'}

CASES = []
BY_STATE = defaultdict(list)
YEAR = 0


def init(build):
    global B
    B = build


def e(x):
    return B.e(x)


# ─────────────────────────── data ───────────────────────────

def state_slug(state):
    return B.slugify(state)


def load(cases):
    """Pick the missing person cases and derive the fields the lists use."""
    global CASES, YEAR
    YEAR = B.TODAY.year
    CASES = [c for c in cases if c['type'] == CASE_TYPE]
    BY_STATE.clear()
    for c in CASES:
        age = c.get('age')
        c['_mp_child'] = isinstance(age, int) and age < 18
        c['_mp_open'] = c['_group'] == 'unsolved'
        c['_mp_years'] = (YEAR - c['year']) if c.get('year') else None
        c['_mp_us'] = not c.get('country') and c.get('state') in B.viz.STATE_ABBR
        if c['_mp_us']:
            BY_STATE[c['state']].append(c)
    return CASES


def newest(cases):
    return sorted(cases, key=lambda c: (-(c.get('year') or 0), c['name']))


def oldest(cases):
    return sorted(cases, key=lambda c: ((c.get('year') or 9999), c['name']))


def state_href(prefix, state):
    return f'{prefix}{SECTION}/{state_slug(state)}/'


def table(cases, prefix, caption=''):
    rows = []
    for c in cases:
        where = ', '.join(x for x in (c.get('city'), c['_region']) if x)
        age = c['age'] if B.known(c.get('age')) else ''
        rows.append([f'<a href="{prefix}cases/{c["id"]}/">{e(c["name"])}</a>', c.get('year') or '',
                     e(where), age, B.badge(c.get('status'), small=True)])
    return ('<div data-mediavine-no-ads>'
            + B.data_table(['Name', 'Year', 'Last seen in', 'Age', 'Status'], rows, caption=e(caption))
            + '</div>')


def tile_figure(prefix, title, sub):
    counts = {s: len(v) for s, v in BY_STATE.items()}
    bins = [2, 4, 7, 12, 10 ** 6]
    fills = {}
    for s, n in counts.items():
        i = next(k for k, b in enumerate(bins) if n <= b)
        fills[B.viz.STATE_ABBR[s]] = (B.viz.SEQ_RAMP[i], B.viz.SEQ_INK[i])
    tips = {B.viz.STATE_ABBR[s]: f'{s}: {B.plural(n, "case")}' for s, n in counts.items()}
    links = {B.viz.STATE_ABBR[s]: state_href(prefix, s) for s in counts}
    W, H, tiles = B.viz.tile_map(fills=fills, links=links, tips=tips)
    legend = ''.join(f'<li><span class="swatch" style="background:{B.viz.SEQ_RAMP[i]}"></span>{lab}</li>'
                     for i, lab in enumerate(['1 to 2', '3 to 4', '5 to 7', '8 to 12', 'More than 12']))
    return f'''<figure class="viz" data-mediavine-no-ads>
        <div class="viz-title">{e(title)}</div>
        <div class="viz-sub">{sub}</div>
        <svg viewBox="0 0 {W} {H}" role="img" aria-label="Tile map of US states shaded by number of missing persons cases" xmlns="http://www.w3.org/2000/svg">{tiles}</svg>
        <ul class="viz-legend">{legend}</ul>
      </figure>'''


def state_chips(prefix):
    items = sorted(BY_STATE.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    return ''.join(f'<a class="breakdown-chip" href="{state_href(prefix, s)}"><strong>{len(v)}</strong> {e(s)}</a>'
                   for s, v in items)


def section_links(prefix, current=None):
    links = [('', 'All missing persons'), ('lists/', 'Lists')]
    out = ''.join(f'<a href="{prefix}{SECTION}/{path}">{e(label)}</a>' for path, label in links if path != current)
    return (out + f'<a href="{prefix}types/unidentified-persons/">Unidentified persons</a>'
            f'<a href="{prefix}map/">Case map</a>')


def crumbs(prefix, trail):
    items = [('Home', ''), (SECTION_LABEL, f'{SECTION}/')] + [
        (label, None if path is None else f'{SECTION}/{path}') for label, path in trail]
    return B.breadcrumb_html(items, prefix)


def crumbs_ld(trail):
    items = [('Home', f'{B.BASE_URL}/'), (SECTION_LABEL, f'{B.BASE_URL}/{SECTION}/')] + [
        (label, f'{B.BASE_URL}/{SECTION}/{path}') for label, path in trail]
    return B.breadcrumb_ld(items)


def collection_ld(name, desc, url, cases=None):
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": name,
          "description": desc, "url": url, "inLanguage": "en-US",
          "isPartOf": {"@type": "WebSite", "name": B.SITE, "url": f"{B.BASE_URL}/"}}
    if cases:
        ld["mainEntity"] = B.item_list_ld(cases)
    return ld


def first_fit(*options, limit=158, floor=120):
    """First option that fits the meta description limit and is not too short; else trim the first."""
    opts = [' '.join(o.split()) for o in options]
    for o in opts:
        if floor <= len(o) <= limit:
            return o
    fitting = [o for o in opts if len(o) <= limit]
    return max(fitting, key=len) if fitting else B.fit(opts[0], limit)


def help_html():
    return f'''<div class="how-to-help">
        <h2 class="how-to-help-heading">If you know something</h2>
        <p class="how-to-help-text">Information about a missing person goes to the investigating agency named on the case page, or to local police. In the United States, the National Missing and Unidentified Persons System (<a href="https://namus.nij.ojp.gov/" target="_blank" rel="noopener noreferrer">NamUs</a>) lists open cases and the agency handling each one, and the National Center for Missing &amp; Exploited Children takes tips about missing children at 1-800-843-5678.</p>
        <p class="how-to-help-note">{B.SITE} is an index of public information and does not take tips. Corrections, including requests from families: <a href="mailto:{B.CONTACT}">{B.CONTACT}</a>.</p>
      </div>'''


# ─────────────────────────── lists ───────────────────────────

def is_wilderness(c):
    return bool(c['_tags'] & WILDERNESS_TAGS) or c['id'] in WILDERNESS_IDS


LISTS = [
    ('unsolved', 'Unsolved Missing Persons Cases', 'Unsolved Missing Persons Cases',
     'Disappearances with no arrest, no conviction and no confirmed answer about what happened. '
     'Newest first.',
     lambda c: c['_mp_open'], newest),
    ('children', 'Missing Children Cases', 'Missing Children Cases',
     'Cases in which the missing person was under 18 when last seen, including cases that have since '
     'been resolved. The status on each entry says how the case stands today.',
     lambda c: c['_mp_child'], newest),
    ('longest-missing', f'Missing for {LONG_YEARS} Years or More', f'People Missing for {LONG_YEARS} Years or More',
     f'Unsolved disappearances from at least {LONG_YEARS} years ago, oldest first. Many are still open '
     'with the original agency, and several have had new searches or DNA work in recent years.',
     lambda c: c['_mp_open'] and c['_mp_years'] is not None and c['_mp_years'] >= LONG_YEARS, oldest),
    ('wilderness', 'Wilderness Disappearances', 'People Who Disappeared in Parks and Wilderness',
     'People last seen in a national park or forest, on a trail, at a campground or in open desert or '
     'mountain country. Each entry links to the search record and the sources.',
     is_wilderness, oldest),
    ('college-students', 'Missing College Students', 'Missing College Students',
     'Students who disappeared from a campus, a college town or on the way to or from one.',
     lambda c: bool(c['_tags'] & STUDENT_TAGS), newest),
    ('solved', 'Solved Missing Persons Cases', 'Missing Persons Cases That Were Solved',
     'Disappearances that ended in a conviction, an identification or another recorded resolution. '
     'The case page says exactly what was established and what was not.',
     lambda c: c['_group'] == 'resolved', newest),
    ('outside-the-us', 'Missing Persons Outside the US', 'Missing Persons Cases Outside the United States',
     'Documented disappearances in other countries, listed with the country where the person was last seen.',
     lambda c: not c['_mp_us'], newest),
]


def list_entries():
    return {slug: order([c for c in CASES if keep(c)]) for slug, _t, _h, _i, keep, order in LISTS}


# ─────────────────────────── renderers ───────────────────────────

def render_hub():
    prefix = '../'
    url = f'{B.BASE_URL}/{SECTION}/'
    n = len(CASES)
    open_n = sum(1 for c in CASES if c['_mp_open'])
    children = sum(1 for c in CASES if c['_mp_child'])
    years = sorted(c['year'] for c in CASES if c.get('year'))
    lists = list_entries()
    recent = newest([c for c in CASES if c['_mp_open']])[:FEATURED_N]
    list_cards = ''.join(f'''<a href="./lists/{slug}/" class="state-card">
          <div class="state-card-header"><span class="state-name">{e(title)}</span><span class="state-count-badge">{len(lists[slug])}</span></div>
          <div class="state-card-meta">{e(B.fit(intro, 120))}</div>
        </a>''' for slug, title, _h, intro, _k, _o in LISTS)
    title = 'Missing Persons Cases: Disappearances by State'
    desc = first_fit(f'{B.plural(n, "missing persons case")} from {len(BY_STATE)} US states, {years[0]} to {years[-1]}: '
                     f'who vanished, where they were last seen, what investigators found and how each case stands. '
                     f'{open_n} are unsolved.',
                     f'{B.plural(n, "missing persons case")} from {len(BY_STATE)} US states, {years[0]} to {years[-1]}: '
                     f'where each person was last seen, what was found and how the case stands today.')
    body = f'''
  <section class="section">
    <div class="section-inner">
      {B.breadcrumb_html([('Home', ''), (SECTION_LABEL, None)], prefix)}
      <h1 class="section-heading">{e(title)}</h1>
      <p class="section-subtext">Documented disappearances, each with the date and place the person was last seen, a dated timeline of the search and investigation, the current status and the sources. The section covers cases from {years[0]} to {years[-1]}, most of them in the United States. It is not a register of every missing person: it holds the cases this index has researched and sourced so far.</p>
      {B.stat_row([(n, 'cases'), (open_n, 'unsolved'), (children, 'under 18 when last seen'), (len(BY_STATE), 'states covered')])}

      <h2 class="sub-heading">Missing persons by state</h2>
      {tile_figure(prefix, 'Cases by state', 'Darker tiles hold more documented cases. This reflects what the index covers so far, not how many people are missing in each state. Select a state to open its page.')}
      <div class="breakdown-row">{state_chips(prefix)}</div>

      <h2 class="sub-heading">Lists</h2>
      <div class="states-grid">{list_cards}</div>

      <h2 class="sub-heading">Most recent unsolved disappearances</h2>
      <div class="cases-grid">{''.join(B.case_card(c, prefix, place='state') for c in recent)}</div>
      <a href="./lists/unsolved/" class="all-state-link">All {open_n} unsolved cases &rarr;</a>

      <h2 class="sub-heading">By decade and status</h2>
      <div data-mediavine-no-ads>{B.decade_figure(CASES, prefix, 'Missing persons cases by decade')}</div>
      <div data-mediavine-no-ads>{B.status_figure(CASES, 'Where these cases stand')}</div>

      <h2 class="sub-heading">Related</h2>
      <p class="section-subtext">A missing person and an unidentified body can be the same case seen from two sides. <a class="prose-link" href="{prefix}types/unidentified-persons/">Unidentified persons</a> and <a class="prose-link" href="{prefix}themes/jane-john-doe/">Doe cases</a> hold the other side, and <a class="prose-link" href="{prefix}types/abductions/">abductions</a> are indexed separately.</p>

      {help_html()}
    </div>
  </section>
'''
    schema = [B.breadcrumb_ld([('Home', f'{B.BASE_URL}/'), (SECTION_LABEL, url)]),
              collection_ld(title, desc, url, recent)]
    return lambda p, m: B.page(title=title, desc=desc, canonical=url, prefix=prefix, body=body, schema=schema,
                               active=NAV_LABEL)


def render_state(state, cases):
    prefix = '../../'
    slug = state_slug(state)
    url = f'{B.BASE_URL}/{SECTION}/{slug}/'
    n = len(cases)
    indexable = n >= MIN_STATE
    ordered = newest(cases)
    open_cases = [c for c in ordered if c['_mp_open']]
    other_cases = [c for c in ordered if not c['_mp_open']]
    open_n = len(open_cases)
    children = sum(1 for c in cases if c['_mp_child'])
    years = sorted(c['year'] for c in cases if c.get('year'))
    span = str(years[0]) if years[0] == years[-1] else f'{years[0]} to {years[-1]}'
    first, last = oldest(cases)[0], ordered[0]
    h1 = f'Missing Persons in {state}'
    title = next(t for t in (f'{h1}: {B.plural(n, "Documented Case")}', f'{h1} | {B.SITE}', h1) if len(t) <= 60)
    names = ', '.join(c['name'] for c in ordered[:3])
    lead = f'{B.plural(n, "missing persons case")} from {state}, {span}, {open_n} unsolved: {names}.'
    desc = first_fit(f'{lead} Where each person was last seen, the search, the investigation and the sources.',
                     f'{lead} Last seen, search, investigation and sources.',
                     f'{lead} Timelines and sources.',
                     f'{B.plural(n, "missing persons case")} from {state}, {span}: {names}. Where each person was '
                     f'last seen, the search, the investigation and the sources.')
    intro = (f'{B.SITE} documents {B.plural(n, "disappearance")} in {e(state)}, from {span}. '
             f'{open_n} {"is" if open_n == 1 else "are"} unsolved and {children} involved someone under 18. ')
    if n > 1:
        intro += (f'The earliest is <a href="{prefix}cases/{first["id"]}/">{e(first["name"])}</a> ({first["year"]}) and '
                  f'the most recent is <a href="{prefix}cases/{last["id"]}/">{e(last["name"])}</a> ({last["year"]}). ')
    intro += 'This page lists the cases the index has researched; it is not a register of everyone missing in the state.'
    links = {B.viz.STATE_ABBR[s]: f'../{state_slug(s)}/' for s in BY_STATE}
    locator = f'''<figure class="viz locator" data-mediavine-no-ads>
        <div class="viz-title">{e(state)}</div>
        <div class="viz-sub">Select another state to see its missing persons cases.</div>
        {B.viz.locator_map(state, links)}
      </figure>'''
    open_html = (f'''<h2 class="sub-heading">Unsolved disappearances ({open_n})</h2>
      <div class="cases-grid">{''.join(B.case_card(c, prefix) for c in open_cases)}</div>''' if open_cases else '')
    other_html = (f'''<h2 class="sub-heading">Resolved or in court ({len(other_cases)})</h2>
      <p class="section-subtext">Cases with an arrest, a trial, a conviction or another recorded outcome. The status on each card is the current one.</p>
      <div class="cases-grid">{''.join(B.case_card(c, prefix) for c in other_cases)}</div>''' if other_cases else '')
    others = ''.join(f'<a href="../{state_slug(s)}/"><strong>{len(v)}</strong> {e(s)}</a>'
                     for s, v in sorted(BY_STATE.items(), key=lambda kv: (-len(kv[1]), kv[0])) if s != state)
    body = f'''
  <section class="section">
    <div class="section-inner">
      {crumbs(prefix, [(state, None)])}
      <h1 class="section-heading">{e(h1)}</h1>
      <p class="section-subtext">{intro}</p>
      {B.stat_row([(n, 'cases'), (open_n, 'unsolved'), (children, 'under 18'), (span, 'years covered')])}
      <div class="case-visuals" style="margin-top:var(--space-6)"><div></div>{locator}</div>
      {open_html}
      {other_html}
      <h2 class="sub-heading">At a glance</h2>
      {table(ordered, prefix, caption=f'Missing persons cases in {state}, newest first')}
      {help_html()}
      <h2 class="sub-heading">More</h2>
      <div class="hub-links"><a href="{prefix}states/{slug}/">All {e(state)} cold cases</a>{section_links(prefix)}</div>
      <h2 class="sub-heading">Other states</h2>
      <div class="hub-links">{others}<a href="../">All states</a></div>
    </div>
  </section>
'''
    schema = [crumbs_ld([(state, f'{slug}/')]), collection_ld(h1, desc, url, ordered)]
    return (lambda p, m: B.page(title=title, desc=desc, canonical=url, prefix=prefix, body=body, schema=schema,
                                active=NAV_LABEL, robots=None if indexable else 'noindex,follow')), indexable


def render_list(slug, title, h1, intro, entries):
    prefix = '../../../'
    url = f'{B.BASE_URL}/{SECTION}/lists/{slug}/'
    n = len(entries)
    indexable = n >= MIN_LIST
    names = ', '.join(c['name'] for c in entries[:3])
    desc = (first_fit(f'{B.plural(n, "case")} on this list, including {names}. {intro}',
                      f'{B.plural(n, "documented case")} on this list, including {names}. Where each person was last '
                      f'seen, the current status and the sources.',
                      f'{B.plural(n, "case")} on this list, including {names}, with timelines and sources.')
            if n else B.fit(f'{title}: {intro}', 158))
    answer = (f'{B.SITE} currently lists {B.plural(n, "case")} in this group, out of {len(CASES)} missing persons '
              f'cases. The list is computed from the case data on every build, so it changes as cases are added '
              f'or their status changes.' if n else
              'No case in the index meets this definition yet. The list is computed from the case data on every build.')
    others = ''.join(f'<a href="../{s}/">{e(t)}</a>' for s, t, *_ in LISTS if s != slug)
    place = 'state'
    main = (f'''{table(entries, prefix, caption=h1)}
      <h2 class="sub-heading">Cases</h2>
      <div class="cases-grid">{''.join(B.case_card(c, prefix, place=place) for c in entries)}</div>''' if n else '')
    body = f'''
  <section class="section">
    <div class="section-inner">
      {crumbs(prefix, [('Lists', 'lists/'), (title, None)])}
      <h1 class="section-heading">{e(h1)}</h1>
      <p class="section-subtext">{e(intro)}</p>
      <p class="case-summary">{e(answer)}</p>
      {main}
      {help_html()}
      <h2 class="sub-heading">Other lists</h2>
      <div class="hub-links">{others}<a href="../">All lists</a>{section_links(prefix, 'lists/')}</div>
    </div>
  </section>
'''
    schema = [crumbs_ld([('Lists', 'lists/'), (title, f'lists/{slug}/')]), collection_ld(h1, desc, url, entries)]
    page_title = next(t for t in (h1, f'{title} | {B.SITE}', title) if len(t) <= 60)
    return (lambda p, m: B.page(title=page_title, desc=desc, canonical=url, prefix=prefix, body=body, schema=schema,
                                active=NAV_LABEL, robots=None if indexable else 'noindex,follow')), indexable


def render_lists_index(lists):
    prefix = '../../'
    url = f'{B.BASE_URL}/{SECTION}/lists/'
    cards = ''.join(f'''<a href="./{slug}/" class="state-card">
          <div class="state-card-header"><span class="state-name">{e(title)}</span><span class="state-count-badge">{len(lists[slug])}</span></div>
          <div class="state-card-meta">{e(B.fit(intro, 140))}</div>
        </a>''' for slug, title, _h, intro, _k, _o in LISTS)
    desc = B.fit(f'{len(LISTS)} lists computed from {len(CASES)} documented missing persons cases: unsolved, '
                 f'children, missing {LONG_YEARS} years or more, wilderness, college students, solved and outside the US.', 158)
    body = f'''
  <section class="section">
    <div class="section-inner">
      {crumbs(prefix, [('Lists', None)])}
      <h1 class="section-heading">Missing Persons Lists</h1>
      <p class="section-subtext">Each list is computed from the case data on every build, using the definition stated at the top of the list.</p>
      <div class="states-grid" style="margin-top:var(--space-8)">{cards}</div>
      <h2 class="sub-heading">More</h2>
      <div class="hub-links">{section_links(prefix, 'lists/')}</div>
    </div>
  </section>
'''
    schema = [crumbs_ld([('Lists', 'lists/')]), collection_ld('Missing persons lists', desc, url)]
    return lambda p, m: B.page(title=f'Missing Persons Lists | {B.SITE}', desc=desc, canonical=url, prefix=prefix,
                               body=body, schema=schema, active=NAV_LABEL)


def write_all(pages):
    """Write every page of the section. Returns a summary string."""
    pages.write(f'{SECTION}/index.html', render_hub(), True, '0.8')
    live = set(RESERVED)
    n_index = 0
    for s in sorted(BY_STATE):
        render, indexable = render_state(s, BY_STATE[s])
        pages.write(f'{SECTION}/{state_slug(s)}/index.html', render, indexable, '0.7')
        live.add(state_slug(s))
        n_index += indexable
    lists = list_entries()
    live_lists = set()
    n_lists = 0
    for slug, title, h1, intro, _k, _o in LISTS:
        render, indexable = render_list(slug, title, h1, intro, lists[slug])
        pages.write(f'{SECTION}/lists/{slug}/index.html', render, indexable, '0.6')
        live_lists.add(slug)
        n_lists += indexable
    pages.write(f'{SECTION}/lists/index.html', render_lists_index(lists), True, '0.6')

    # stale directories (a state that lost its last case, a renamed list) become redirect stubs
    stubs = 0
    for base, keep, target in ((os.path.join(ROOT, SECTION), live, f'{B.BASE_URL}/{SECTION}/'),
                               (os.path.join(ROOT, SECTION, 'lists'), live_lists, f'{B.BASE_URL}/{SECTION}/lists/')):
        for d in sorted(os.listdir(base)):
            if os.path.isdir(os.path.join(base, d)) and d not in keep:
                with open(os.path.join(base, d, 'index.html'), 'w', encoding='utf-8') as f:
                    f.write(B.redirect_stub(target))
                stubs += 1
    return (f'Missing persons: {len(CASES)} cases, {len(BY_STATE)} state pages ({n_index} indexable), '
            f'{len(LISTS)} lists ({n_lists} indexable), {stubs} redirect stubs')
