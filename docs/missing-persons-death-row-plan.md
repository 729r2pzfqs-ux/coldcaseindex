# Missing persons and death row sections: plan

Status (2026-12-13): missing persons phase 1 shipped. Death row phase 1 shipped: `data/death-row.json`
holds 90 people (43 from serial killer profiles, 47 from case files), rendered by `scripts/death_row.py`
as the hub, 26 jurisdiction pages (11 indexable) and 5 lists. Differences from the plan below: no
per-person pages yet (each name links to its profile or case file), no upcoming-executions page (no
entry has a scheduled date), and no header nav link (footer and cross-links only, the header is full).
Open points: California entries stay "On death row" until the commutations announced in November 2026
are recorded; the Joseph Edward Duncan death date differs by a day inside the anthony-martinez-1997
case (March 28 vs 29, 2021), so the entry gives the month only.

Death row phase 2 (Texas) shipped the same day: `data/death-row-rosters/texas.json` (161 on death
row, 605 executions since 1982, 4 scheduled dates) is written by `scripts/fetch_texas_death_row.py`
and rendered on `/death-row/texas/`, `/death-row/texas/inmates/` and `/death-row/texas/executions/`.
Race and date of birth are not published. The roster is not refreshed automatically yet: run the
fetch script in the weekly update (the cloud environment now allows tdcj.texas.gov,
deathpenaltyinfo.org and en.wikipedia.org). Other states (phase 3) need their own fetch script and
a file in the same shape.

Decided by Juha on 2026-12-13: both topics become sections of coldcaseindex.com, not new sites.
Search figures are Ahrefs, US, monthly, 13 Dec 2026 (KD = keyword difficulty).

## 1. Missing persons (`/missing-persons/`)

### 1.1 Why

The index already holds 201 `Missing Person` cases (170 unsolved, 85 under 18, 45 states), but
they were only reachable through `/types/missing-persons/`, one long hub. The section gives them
state pages and lists that match how people search.

| Query | Volume | KD | Page |
|---|---|---|---|
| missing persons / missing people | 8,700 / 6,700 | 58 / 38 | hub |
| missing persons cases (traffic potential 10,000) | 500 | 39 | hub |
| famous missing persons cases | 350 | 14 | hub |
| unsolved missing persons cases | 200 | 34 | `lists/unsolved/` |
| missing children cases (traffic potential 11,000), famous missing children | 150, 100 | 23, 2 | `lists/children/` |
| missing persons [state]: Ohio 200, Florida 150, Texas 100 | | 2 to 3 | `/<state>/` |
| missing 411, missing hikers, missing in national parks | 11,000, 800, 70 | 4, 0, 11 | `lists/wilderness/` |
| missing college students | 60 | 4 | `lists/college-students/` |
| unsolved / unexplained / strange disappearances | 300, 250, 200 | 7, 9, 2 | hub, `lists/longest-missing/` |

Incumbents: charleyproject.org (about 11,200 Ahrefs visits), NamUs, NCMEC, state police pages.

### 1.2 Phase 1 (shipped)

Rendered by `scripts/missing_persons.py` from `data/cases.json`; no new data file.

- `/missing-persons/`: hub with tile map, state chips, lists, newest unsolved cases, decade and
  status charts.
- `/missing-persons/<state>/`: one page per US state with at least one case (45), `noindex`
  below 3 cases (28 indexable). Unsolved cases first, then resolved, then a table.
- `/missing-persons/lists/` and seven computed lists: `unsolved`, `children` (under 18),
  `longest-missing` (unsolved 40 years or more), `wilderness`, `college-students`, `solved`,
  `outside-the-us`. `noindex` below 5 entries.
- Links in: header nav, footer, `/states/<state>/`, `/types/missing-persons/`, and every missing
  person case page (state page and lists).
- `check.py` requires the hub, the lists index and a page for every state with a case.

The wilderness list matches tags (`national park`, `wilderness disappearance`, `hiker`, `hiking`,
`campground`, `desert`, `national forest`, `great smoky mountains`) plus five untagged ids listed in
the module. Tag new cases `wilderness disappearance` instead of extending that id list.

### 1.3 Phase 2 (next)

1. **Outcome field.** Status says how the investigation stands, not whether the person was found.
   Add `outcome` to missing person cases: `Still missing`, `Found alive`, `Remains found`,
   `Declared dead`. Needs each of the 201 cases read once. Unlocks `lists/found-alive/`,
   `lists/remains-found/`, and an honest "still missing" count on every page.
2. **Fill thin states.** 17 state pages are `noindex`. Priority by search demand and current
   count: Ohio (4 cases, 200 searches), Texas (4), North Carolina (2), Oregon (1), and the states
   with none (Colorado, Louisiana, Oklahoma, Arkansas, Delaware, Rhode Island). The weekly update
   task should add missing persons cases from these states first.
3. **Wilderness depth.** `missing 411` and `missing hikers` are the largest low-difficulty terms.
   Add national park and trail disappearances (NPS cold case pages are the official source) until
   the list holds 40 or more, then split by park.
4. **Statistics and answer pages**, as in the serial killers section: cited national figures
   (NCIC, NamUs, NCMEC) in a facts file, for queries such as "how many people go missing each
   year". Volumes not yet checked.
5. **Watch for overlap** between `/missing-persons/` and `/types/missing-persons/` in Search
   Console. If both rank for the same queries, redirect the type hub to the section.

## 2. Death row (`/death-row/`)

### 2.1 Why

Same readers as the rest of the site, and the largest proven demand found in the Dec 2026 niche
study: deathpenaltyinfo.org gets about 200,000 Ahrefs visits a month and murderpedia.org (not
updated since 2017) about 26,600.

| Query | Volume | KD |
|---|---|---|
| texas death row | 6,500 | 45 |
| death row inmates | 2,600 | 47 |
| women on death row | 2,400 | 25 |
| upcoming executions | 2,100 | 30 |
| tennessee death row | 1,900 | 33 |
| florida death row | 1,000 | 54 |
| death row last meals | 800 | 4 |
| how many people are on death row | 800 | 41 |
| alabama / oklahoma / ohio death row | 600 / 400 / 400 | 14 / 2 / 24 |
| california death row inmates | 400 | 34 |
| executions 2026 | 300 | n/a |
| arizona / missouri / south carolina death row | 250 / 250 / 200 | 11 / 15 / 12 |
| georgia / north carolina / utah death row | 150 each | 13 to 16 |

Head terms are held by deathpenaltyinfo.org, state prison sites and Wikipedia. The opening is the
long tail: one page per person (searched by name around every execution date), the lower-KD
states, and lists.

### 2.2 What the site already has

- 23 serial killer profiles with `fate: Executed`, plus profiles with a death sentence still in
  force or who died on death row.
- 91 case files whose record mentions a death sentence or an execution (to be reviewed by hand;
  some mentions are about other people).

### 2.3 Data: `data/death-row.json`

One object per person sentenced to death. Researched and verified like the serial killer profiles;
the build never edits it.

`id, name, aliases, born, gender, jurisdiction` (state or `Federal`), `county, sentenced` (date),
`status, statusDate, executionDate, method, scheduled` (date of a pending warrant), `crimeDate,
crimeSummary, victims` (named only where sources name them), `lastStatement` (only from an official
record, with its source), `profile` (serial killer id), `cases` (case ids), `narrative, timeline,
sources` (at least two, one official), `verified`.

`status` is one of: `On death row`, `Execution scheduled`, `Executed`, `Died on death row`,
`Sentence commuted`, `Resentenced`, `Conviction overturned`, `Exonerated`.

### 2.4 Pages

| Path | Content |
|---|---|
| `/death-row/` | hub: counts, tile map of the 27 death penalty states, upcoming dates, lists |
| `/death-row/<state>/`, `/death-row/federal/` | who is on death row, who was executed, method, last execution, link to the official roster |
| `/death-row/<id>/` | one page per person: crime, trial, sentence, appeals, status, timeline, sources, linked case files and profile |
| `/death-row/upcoming-executions/` | scheduled dates from the data; past dates flagged like `/watch/` |
| `/death-row/executions/<year>/` | executions by year |
| `/death-row/lists/<slug>/` | women, executed serial killers, longest on death row, exonerated, commuted |
| `/death-row/statistics/` | cited national figures in a facts file |

### 2.5 Sources and access

- State corrections rosters and execution lists (public records). Texas publishes every executed
  person with the offence summary and last statement, and the current roster.
- Court opinions for the facts of each case.
- deathpenaltyinfo.org and Wikipedia lists for cross-checking and for dates of pending warrants.
  Cite them; do not copy their databases wholesale.

The cloud build environment cannot reach these hosts (13 Dec 2026): `tdcj.texas.gov`,
`deathpenaltyinfo.org`, `en.wikipedia.org` and the other state corrections sites are outside the
network allowlist. They must be allowed, or the research run on the Mac, before phase 2.

### 2.6 Phases

1. **Seed from the site's own verified records.** Every serial killer profile and case file with a
   death sentence becomes an entry (about 100 to 120 after review), cross-linked both ways. Ships
   the hub, state pages, person pages, the executed list and upcoming executions.
2. **Texas.** Current death row plus executions from 2015 on, from the state's records.
3. **Other states by demand:** Tennessee, Florida, Alabama, Oklahoma, Ohio, California, Arizona,
   Missouri, South Carolina.
4. **Upkeep.** The weekly update task checks scheduled dates, records executions, stays and
   commutations, and adds new death sentences.

### 2.7 Rules

- The editorial bar in `scripts/BUILD.md` applies. Write "sentenced to death for", state pending
  appeals, and state overturned convictions and exonerations precisely.
- No commentary for or against the death penalty. No last-meal or execution detail beyond what an
  official record states.
- Victims come first in each summary and are named only where the sources name them.
- Before launch, confirm with Mediavine that execution pages are acceptable for ads.
- Header nav is full at nine links (tightened between 901 and 1240px). A tenth needs the links
  grouped, for example Serial Killers, Missing Persons and Death Row under one "Sections" menu.
