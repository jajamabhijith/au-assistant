"""
Which PDFs we ingest. General logic, no hand-picked lists (Dec 15):

1. WHAT it is - from the folder, then the file name (Dec 6: folder names alone are often misleading).
2. WHERE it is linked - the pages that link to it (pdf_links, refreshed by every crawl).

    forms                                   -> 'catalogue': listed with a download link, not downloaded
    other websites' PDFs, media coverage,
    investor, corporate, reports, market
    commentary, monthly lists, old/test
    versions, other websites, other-language
    copies of notices; other-language
    copies of PDFs that exist in English    -> skip, wherever they are linked
    other-language PDFs with no English
    copy                                    -> 'catalogue' (download links per language), never read
    core customer documents (charges, key
    facts, rates, T&C, customer policies,
    RBI notices, FAQs, lounge lists)        -> keep, if any live page links to them
    anything else (brochures, guides,
    benefit sheets, scheme guidelines ...)  -> keep only if a customer page (scope 'include') links to it;
                                               linked only from blogs/news/campaigns ('low') -> skip
    no live page links to it any more       -> skip (AU removed it; it drops out on the next run)
"""

import re
from urllib.parse import unquote, urlparse

W = r"(?<![a-z])"   # word start (so 'rate' doesn't match 'corporate')
E = r"(?![a-z])"    # word end
FOLDER_RULES = [   # (type, regex on the full path) - checked before the file-name rules
    ("old version", r"/old/|[-_]old\.pdf$|/test/"),        # superseded fee schedules, test uploads (Dec 15)
    ("investor / disclosures", r"/press-release/|/other-reports/|/investor"),
    ("corporate policy", r"/csr"),
    ("market commentary", r"/market-insights|/au-insights|newsletter"),
    ("legal notice (personal data)", r"possess|sarfaesi|auction|demand-?notice|sale-?notice"),  # borrowers' names/addresses
    ("regulator document", r"master-?direction"),          # RBI's own text: link it, don't index it (Dec 15)
    ("customer notice", r"/notice-board-language/[^/]+/english\.pdf$"),
    ("terms & conditions", r"/terms-and-conditions/"),
    ("notice (other language)", r"/notice-board-language/"),
    ("forms", r"/au-forms/|/loan-agreements/|letter-formats/"),
    ("charges", r"/service-fees?/"),                       # per-account fee schedules, e.g. Paryatan_Current_Account_V4
]
MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
PDF_TYPES = [
    ("lounge list", r"lounge"),
    ("customer FAQ", r"faqs?"),
    ("key facts / MITC", r"mitc|kfs|key-?fact|most-?imp"),
    ("charges", W + r"(charges?|schedule|fees?|soc|tariff|reckoner|service-?fees?)" + E),
    ("investor / disclosures", r"press-?release|earnings|annual-?report-fy\d+$|shareholding|investor|basel|pillar|"
                               r"agm|outcome|financial-?result|esop|debenture|analyst|credit-?rating|q[1-4]-?fy|"
                               r"mgt-?\d|brsr|presentation|roundtable"),
    ("media coverage", r"interview|rich-?list|bloomberg|in-the-news|media-?coverage"),
    ("corporate policy", r"law-?enforcement|intelligence-?agenc|csr|dividend|whistle|vigil|rpt|related-?party|directors|archival|preservation|"
                         r"fair-?disclosure|insider|remuneration|nomination-?and|sustainability|esg|board|brand-?(guide|identity)"),
    ("rates", r"interest|" + W + r"(rates?|roi|mclr|apr)" + E),
    ("terms & conditions", r"tnc|t-?&-?c|terms|condition|member-?agreement|" + W + r"tc" + E),
    ("forms", r"form|application|nomination|declaration|mandate|undertaking"),
    ("customer policy / code", r"policy|code|charter|grievance|ombudsman|fair-?practice|compensation|unclaimed"),
    ("disclosures / reports", r"disclosure|report|notice"),
    ("monthly list", W + MONTH + r"[-'_ ]*(20)?\d{2}" + E),  # 'AU Select (Mutual Funds) MARCH'25': changes monthly
    ("product brochure", r"brochure|leaflet|benefit|feature|card|account|deposit|loan|insurance"),
]
KEEP = {  # type -> content type used for ranking
    "charges": "charges", "key facts / MITC": "charges", "rates": "rates",
    "terms & conditions": "policy", "customer policy / code": "policy",
    "customer notice": "support", "lounge list": "product", "customer FAQ": "support",
}
CATALOGUE = {"forms", "language-only document"}     # listed with download links, not downloaded
SKIP = {"legal notice (personal data)", "regulator document", "media coverage", "investor / disclosures", "corporate policy", "market commentary", "disclosures / reports", "monthly list",
        "old version", "other website", "notice (other language)", "other language copy"}
CUSTOMER_PAGE = "include"   # pages.scope of product / service / support pages
LANGUAGES = {"english": "English", "hindi": "Hindi", "tamil": "Tamil", "telugu": "Telugu", "bengali": "Bengali",
             "bangla": "Bengali", "marathi": "Marathi", "gujarati": "Gujarati", "gujrati": "Gujarati",
             "kannada": "Kannada", "malayalam": "Malayalam", "odia": "Odia", "oriya": "Odia", "punjabi": "Punjabi", "panjabi": "Punjabi",
             "bangali": "Bengali", "gujrathi": "Gujarati", "telgu": "Telugu", "malyalam": "Malayalam",
             "assamese": "Assamese", "urdu": "Urdu"}


def file_stem(url: str) -> str:
    u = unquote(urlparse(url).path.rsplit("/", 1)[-1]).lower().replace(" ", "-").replace("_", "-")
    return re.sub(r"\.pdf$", "", u)


AU_HOSTS = ("au.bank.in", "aubank.in")     # aubank.in = AU's old domain, still linked from some pages
BROKEN = re.compile(r"/(https?):/+(.+)$", re.I)


def repair_url(url: str) -> str:
    """A link written as 'https:/www.aubank.in/x.pdf' (one slash) is read by browsers as a path on our site:
    https://www.au.bank.in/.../https:/www.aubank.in/x.pdf  ->  https://www.aubank.in/x.pdf"""
    m = BROKEN.search(urlparse(url).path)
    return f"{m.group(1).lower()}://{m.group(2)}" if m else url


def is_au(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in AU_HOSTS)


def other_language(stem: str) -> bool:
    """'consolidated-soc-telugu' -> True; 'fastag-term-hindi-and-english' -> False (has English in it)."""
    words = set(re.split(r"[^a-z]+", stem))
    return "english" not in words and any(w in LANGUAGES or w.rstrip("b") in LANGUAGES for w in words if w)


def base_words(stem: str) -> frozenset[str]:
    """The name's words without language words, order ignored: 'credit-card-mitc-hindi' == 'mitc-credit-card'."""
    return frozenset(w for w in re.split(r"[^a-z0-9]+", stem)
                     if w and w not in LANGUAGES and w.rstrip("b") not in LANGUAGES)


def language_copies_to_skip(urls) -> set[str]:
    """Other-language PDFs that have an English twin (same name words, any order): skipped - the English one is read.
    Language copies WITHOUT an English twin are not returned: they become one catalogue entry with a download link
    per language. They are never read: Indic PDF text often extracts as scrambled characters (Dec 15)."""
    urls = list(urls)
    english = {base_words(file_stem(u)) for u in urls if not other_language(file_stem(u))}
    return {u for u in urls if other_language(file_stem(u)) and base_words(file_stem(u)) in english}


def pdf_type(url: str, skip_copies: set[str] | None = None) -> str:
    """skip_copies: from language_copies_to_skip(all PDF urls). Without it, every language copy is skipped."""
    url = repair_url(url)
    if not is_au(url):
        return "other website"        # uidai.gov.in, visa.co.in ...: not AU's content; the bot can link the page instead
    path = unquote(urlparse(url).path).lower()
    folder = next((name for name, pat in FOLDER_RULES if re.search(pat, path)), None)
    if folder in SKIP or folder in CATALOGUE or folder == "customer notice":
        return folder                      # forms keep all languages; notices have their own language folders
    stem = file_stem(url)
    if other_language(stem):               # checked before content folders ('/terms-and-conditions/mitc-tamil.pdf')
        if skip_copies is None or url in skip_copies:
            return "other language copy"   # the English twin is read
        return "language-only document"    # no English twin: listed with download links, not read
    if folder:
        return folder
    for name, pat in PDF_TYPES:
        if re.search(pat, stem):
            return name
    return "other"


def decide(url: str, linked_from: set[str] | frozenset[str] = frozenset({CUSTOMER_PAGE}),
           skip_copies: set[str] | None = None) -> dict:
    """scope, type, content type and a readable title for a PDF link.
    linked_from: scopes of the live pages that link to it (empty = no page links it any more).
    skip_copies: language_copies_to_skip(all PDF urls), so a document without an English copy is still read once."""
    t = pdf_type(url, skip_copies)
    if t == "customer notice":     # .../notice-board-language/rtgs-neft-timings/English.pdf -> "Rtgs neft timings (notice)"
        topic = unquote(urlparse(url).path).rstrip("/").split("/")[-2]
        title = topic.replace("-", " ").strip().capitalize() + " (notice)"
    else:
        title = file_stem(url).replace("-", " ").strip().capitalize() + " (PDF)"
    if not linked_from:
        return {"scope": "exclude", "pdf_type": "not linked any more", "content_type": None, "title": title}
    if t in CATALOGUE:
        return {"scope": "catalogue", "pdf_type": t, "content_type": "support", "title": form_title(url)}
    if t in SKIP:
        return {"scope": "exclude", "pdf_type": t, "content_type": None, "title": title}
    if t in KEEP:
        return {"scope": "include", "pdf_type": t, "content_type": KEEP[t], "title": title}
    if CUSTOMER_PAGE in linked_from:     # brochures, guides, benefit sheets ... on a product/service page
        return {"scope": "include", "pdf_type": t, "content_type": "product", "title": title}
    return {"scope": "exclude", "pdf_type": t + " (not on a customer page)", "content_type": None, "title": title}


# ---------- catalogue entries (forms; other-language copies of notices) ----------

MONTH_TAIL = re.compile(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*$")


def _words(url: str) -> list[str]:
    return [w for w in re.split(r"[^a-z0-9]+", file_stem(url)) if w]


def _strip_tail(token: str) -> str:
    """Glued file-name endings: 'formenglishoct2025pdf' -> 'formenglish' (drops 'pdf', digits, a month at the end)."""
    t = re.sub(r"pdf$", "", token)
    t = re.sub(r"\d+", "", t)
    return MONTH_TAIL.sub("", t) if len(t) > 6 else t


def _glued_language(token: str) -> str | None:
    """A language glued to a word: 'formenglish' / 'termdepositformodia' -> that language (ends or starts with it)."""
    t = _strip_tail(token)
    for name, lang in LANGUAGES.items():
        if t != name and len(t) > len(name) + 2 and (t.endswith(name) or t.startswith(name)):
            return lang
    return None


def language_of(url: str) -> str:
    """'English' if the file name names no language (most English forms don't)."""
    words = _words(url)
    for w in words:
        if w in LANGUAGES:
            return LANGUAGES[w]
        if w.rstrip("b") in LANGUAGES:          # 'Kannada_B.pdf'
            return LANGUAGES[w.rstrip("b")]
    for w in words:                             # 'Term-deposit-form-termdepositformodiajuly2025.pdf'
        lang = _glued_language(w)
        if lang:
            return lang
    return "English"


LONG_WORD = 15      # longer 'words' are glued names ('termdepositformodia'); dropped when real words exist


def form_title(url: str) -> str:
    """Readable form title from AU's file names, which often repeat the title with the old file name glued on:
    'Term-deposit-form(English)-term_deposit_form(english)oct2025.pdf' -> 'Term deposit form'."""
    words = []
    for w in _words(url):
        if w in LANGUAGES or w.rstrip("b") in LANGUAGES or w == "pdf":
            continue
        t = _strip_tail(w)
        lang = _glued_language(w)
        if lang:                                   # 'formenglish' -> 'form'
            name = next(n for n, v in LANGUAGES.items() if v == lang and (t.endswith(n) or t.startswith(n)))
            t = t.removesuffix(name) if t.endswith(name) else t.removeprefix(name)
        if t and t not in words and not re.fullmatch(MONTH, t):     # 'oct2025' -> 'oct': a date, not a word
            words.append(t)
    # a glued copy of the other words ('aofindividuals' next to 'aof', 'individual') adds nothing
    words = [w for w in words if sum(o in w for o in words if o != w and len(o) > 2) < 2]
    short = [w for w in words if len(w) <= LONG_WORD]
    words = short if short else words[:1]
    return " ".join(words).capitalize() or "Form"


def form_key(title: str) -> str:
    """Grouping key that ignores spaces and a trailing 'form': 'Term deposit form' == 'Termdepositform'."""
    return re.sub(r"[^a-z]", "", title.lower()).removesuffix("form")


def form_category(url: str) -> str:
    """The folder: '/pdfs/au-forms/customer-service-forms/x.pdf' -> 'Customer service forms'."""
    folder = unquote(urlparse(url).path).rstrip("/").split("/")[-2]
    return folder.replace("-", " ").strip().capitalize()


def group_variants(urls: list[str]) -> dict[tuple[str, str], dict[str, str]]:
    """Same form in several languages -> one entry: {(category, title): {language: url}}.
    Copies are matched by form_key (spaces ignored); the entry's title is the most readable one (most words)."""
    groups: dict[tuple[str, str], dict[str, str]] = {}
    titles: dict[tuple[str, str], str] = {}
    for u in sorted(urls):
        title = form_title(u)
        k = (form_category(u), form_key(title))
        groups.setdefault(k, {}).setdefault(language_of(u), u)
        if k not in titles or len(title.split()) > len(titles[k].split()):
            titles[k] = title
    return {(k[0], titles[k]): v for k, v in groups.items()}