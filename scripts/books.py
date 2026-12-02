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


SEARCH_URL = f'https://www.amazon.com/s?k=true+crime+cold+case+books&i=stripbooks&tag={TAG}'
LINK_ATTRS = 'target="_blank" rel="sponsored nofollow noopener"'


# Top sticky bar: shown below the sticky site header once the CTA has scrolled up out of view,
# hidden again while the CTA or the further-reading list is on screen. Dismissal lasts for the
# browser session. The bottom of the viewport is left to Mediavine's sticky ad.
BAR_JS = ("(function(){function init(){var bar=document.getElementById('aff-bar'),cta=document.getElementById('amazon-cta'),"
          "rd=document.querySelector('.case-reading'),hd=document.querySelector('.site-header');"
          "if(!bar||!cta||!('IntersectionObserver' in window))return;"
          "try{if(sessionStorage.getItem('affBarClosed'))return;}catch(e){}"
          "var closed=false,above=false,inView={};"
          "function place(){bar.style.top=(hd?hd.offsetHeight:0)+'px';}"
          "function upd(){bar.hidden=closed||!above||inView.c||inView.r;}"
          "place();window.addEventListener('resize',place);"
          "bar.querySelector('.aff-bar-close').addEventListener('click',function(){closed=true;upd();"
          "try{sessionStorage.setItem('affBarClosed','1');}catch(e){}});"
          "new IntersectionObserver(function(es){es.forEach(function(x){var k=x.target===cta?'c':'r';"
          "inView[k]=x.isIntersecting;if(k==='c')above=!x.isIntersecting&&x.boundingClientRect.top<0;});upd();},"
          "{threshold:0}).observe(cta);"
          "if(rd)new IntersectionObserver(function(es){es.forEach(function(x){inView.r=x.isIntersecting;});upd();},"
          "{threshold:0}).observe(rd);}"
          "if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();"
          "})();")


def cta_html(c):
    """Button under the case summary: the book about this case if there is one, else a book search."""
    own = CASE_BOOKS.get(c['id'], [])
    if own:
        asin, title, _a, _b = BOOKS[own[0]]
        href, label = url(asin), f'Read {e(title)} on Amazon'
    else:
        href, label = SEARCH_URL, 'Browse true crime books on Amazon'
    bar_label = 'The book about this case' if own else 'True crime reading'
    short = 'Get the book on Amazon' if own else 'True crime books on Amazon'
    return f'''<div class="top-cta" id="amazon-cta" data-mediavine-no-ads>
        <a class="cta-btn" href="{href}" {LINK_ATTRS}>{label}</a>
        <span class="cta-disc">Affiliate link. As an Amazon Associate, ColdCaseIndex earns from qualifying purchases.</span>
      </div>
      <div class="aff-bar" id="aff-bar" hidden data-mediavine-no-ads>
        <div class="aff-bar-inner">
          <span class="aff-bar-label">{bar_label}</span>
          <a class="aff-bar-btn" href="{href}" {LINK_ATTRS}><span class="aff-long">{label}</span><span class="aff-short">{short}</span></a>
          <a class="aff-bar-disc" href="../../privacy/#affiliate-links">Affiliate link</a>
          <button type="button" class="aff-bar-close" aria-label="Dismiss">&times;</button>
        </div>
      </div>
      <script>{BAR_JS}</script>'''


def books_html(c):
    """Plain further-reading list lower on the page."""
    own = set(CASE_BOOKS.get(c['id'], []))
    items = []
    for k in pick(c):
        asin, title, author, blurb = BOOKS[k]
        tag = ' <span class="reading-tag">(about this case)</span>' if k in own else ''
        items.append(f'<li><a href="{url(asin)}" {LINK_ATTRS}><cite>{e(title)}</cite></a> '
                     f'by {e(author)}{tag}. {e(blurb)}</li>')
    return f'''<div class="case-reading">
        <h2 class="section-label">Further reading</h2>
        <ul class="reading-list">
          {''.join(items)}
        </ul>
        <p class="case-reading-more">More on cold case investigation: <a href="{SEARCH_URL}" {LINK_ATTRS}>browse true crime books on Amazon</a>.</p>
        <p class="case-reading-disc">{DISCLOSURE}</p>
      </div>'''
