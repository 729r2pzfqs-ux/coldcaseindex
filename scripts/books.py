"""Recommended books on case pages, linked through Amazon Associates.

Every ASIN below is the ISBN-10 of a US print edition, checked against amazon.com/dp/<ASIN>
(the page title must name the book) before it was added. Re-check any ASIN you add or change.

Picks are made in this order, three per page:
  1. books about this exact case (CASE_BOOKS, keyed by case id),
  2. books matched to the case's type or normalised tags (RULES),
  3. general cold-case reading (FALLBACK).
Case-specific books are listed by id only, never by tag, so a book about one offender is not
shown on a case where that person was only a suspect.
"""
from html import escape as e

TAG = 'coldcaseindex-20'
DISCLOSURE = 'As an Amazon Associate, ColdCaseIndex earns from qualifying purchases.'

BOOKS = {
    'ill-be-gone': ('0062319795', "I'll Be Gone in the Dark", 'Michelle McNamara',
                    'The search for the Golden State Killer, and how one writer kept a cold case alive.'),
    'in-cold-blood': ('0679745580', 'In Cold Blood', 'Truman Capote',
                      'The 1959 Clutter family murders in Kansas; the book that defined modern true crime.'),
    'mindhunter': ('1501191969', 'Mindhunter', 'John Douglas & Mark Olshaker',
                   "Inside the FBI's Behavioral Science Unit and the origins of criminal profiling."),
    'helter-skelter': ('0393322238', 'Helter Skelter', 'Vincent Bugliosi & Curt Gentry',
                       'The prosecutor’s account of the Manson Family murders and trial.'),
    'stranger-beside-me': ('0451203267', 'The Stranger Beside Me', 'Ann Rule',
                           'A crime writer who worked beside Ted Bundy recounts his crimes and capture.'),
    'zodiac': ('0425212181', 'Zodiac', 'Robert Graysmith',
               'The Zodiac attacks, the ciphers and the decades-long investigation in Northern California.'),
    'flower-moon': ('0307742482', 'Killers of the Flower Moon', 'David Grann',
                    'The Osage murders of the 1920s and the birth of the FBI.'),
    'dead-close': ('1538746832', 'We Keep the Dead Close', 'Becky Cooper',
                   'The 1969 killing of Jane Britton at Harvard and the fifty years it took to name a suspect.'),
    'cases-haunt': ('0684846004', 'The Cases That Haunt Us', 'John Douglas & Mark Olshaker',
                    'A profiler revisits famous unsolved and disputed cases, from Jack the Ripper to JonBenét Ramsey.'),
    'skeleton-crew': ('1451657595', 'The Skeleton Crew', 'Deborah Halber',
                      'How amateur online sleuths help put names to unidentified remains and the long missing.'),
    'unmasked': ('1250622808', 'Unmasked', 'Paul Holes',
                 'A cold case investigator on DNA, genetic genealogy and the cases that stayed with him.'),
    'american-predator': ('0143129708', 'American Predator', 'Maureen Callahan',
                          'The FBI hunt for Israel Keyes and the victims still unidentified.'),
    'emmett-till': ('1476714843', 'The Blood of Emmett Till', 'Timothy B. Tyson',
                    'The 1955 lynching of Emmett Till, the acquittal and the reckoning that followed.'),
    'innocent-man': ('0440243831', 'The Innocent Man', 'John Grisham',
                     'A small-town murder, a wrongful conviction and the DNA evidence that overturned it.'),
    'lost-girls': ('0062183656', 'Lost Girls', 'Robert Kolker',
                   'The women whose disappearances led to the Gilgo Beach investigation on Long Island.'),
}

CASE_BOOKS = {
    'golden-state-killer': ['ill-be-gone', 'unmasked'],
    'zodiac-killer': ['zodiac'], 'zodiac-1968-benicia': ['zodiac'],
    'zodiac-lake-berryessa': ['zodiac'], 'zodiac-paul-stine': ['zodiac'],
    'charles-manson-victims': ['helter-skelter'],
    'ted-bundy-victims': ['stranger-beside-me'], 'ted-bundy-washington': ['stranger-beside-me'],
    'fsu-chi-omega-murders': ['stranger-beside-me'], 'kimberly-leach': ['stranger-beside-me'],
    'jane-britton': ['dead-close'],
    'emmett-till': ['emmett-till'],
    'israel-keyes-victims': ['american-predator'],
    'long-island-serial-killer': ['lost-girls'], 'shannan-gilbert-2010': ['lost-girls'],
    'valerie-mack': ['lost-girls'],
    'black-dahlia': ['cases-haunt'], 'lindbergh-baby': ['cases-haunt'],
    'jack-the-ripper-1888': ['cases-haunt'],
}

# (case types, normalised tags, books): a rule applies when the type or any tag matches.
RULES = [
    (set(), {'genetic genealogy', 'dna doe project', 'othram', 'parabon nanolabs'}, ['unmasked', 'ill-be-gone']),
    ({'Unidentified Person'}, {'jane doe', 'john doe', 'unidentified victims'}, ['skeleton-crew']),
    (set(), {'civil rights', 'civil rights era'}, ['emmett-till']),
    (set(), {'wrongful conviction', 'exoneration', 'conviction overturned'}, ['innocent-man']),
    ({'Serial Killer Victims'}, {'serial killer'}, ['mindhunter']),
    ({'Missing Person'}, {'body never found'}, ['skeleton-crew']),
    (set(), {'indigenous', 'mmiw'}, ['flower-moon']),
    (set(), {'historical'}, ['in-cold-blood', 'cases-haunt']),
    (set(), {'fbi case'}, ['mindhunter']),
]

FALLBACK = ['ill-be-gone', 'unmasked', 'in-cold-blood', 'skeleton-crew', 'mindhunter']


def pick(c, n=3):
    keys = list(CASE_BOOKS.get(c['id'], []))
    for types, tags, books in RULES:
        if c['type'] in types or c['_tags'] & tags:
            keys += books
    keys += FALLBACK
    out = []
    for k in keys:
        if k not in out:
            out.append(k)
    return out[:n]


def url(asin):
    return f'https://www.amazon.com/dp/{asin}?tag={TAG}'


def books_html(c):
    cards = []
    own = set(CASE_BOOKS.get(c['id'], []))
    for k in pick(c):
        asin, title, author, blurb = BOOKS[k]
        label = '<span class="book-label">About this case</span>' if k in own else ''
        cards.append(f'''<a class="book-card" href="{url(asin)}" target="_blank" rel="sponsored nofollow noopener">
            {label}<span class="book-title">{e(title)}</span>
            <span class="book-author">{e(author)}</span>
            <span class="book-blurb">{e(blurb)}</span>
            <span class="book-cta">View on Amazon &rarr;</span>
          </a>''')
    return f'''<div class="case-books" data-mediavine-no-ads>
        <h2 class="section-label">Recommended books</h2>
        <p class="case-books-note">Further reading on cold case investigation and true crime, chosen for the kind of case this is.</p>
        <div class="book-grid">{''.join(cards)}</div>
        <p class="case-books-disclosure">{DISCLOSURE} Links open Amazon.com.</p>
      </div>'''
