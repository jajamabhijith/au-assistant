"""
Which URLs we ingest (Dec 6 decision: 948 core pages, blogs/campaigns at low weight, corporate/forms excluded).

include  - products, rates, charges, support, policies: the core answers
low      - blogs, campaigns, offers, news: indexed but ranked low, never a source for rates or fees
exclude  - not useful for customer questions (investor relations, careers, forms) or not authoritative (/hi/)

Rules are checked in order; the first match wins. Each rule has a reason, shown in reports and the admin console.
"""

import re
from urllib.parse import urlparse

RULES = [
    # (scope, reason, regex on the URL path)
    ("exclude", "Hindi machine translation (English is the source of truth)", r"^/hi(/|$)"),
    # Dec 6 decisions (section_map.csv): these look corporate/form-like but hold customer material
    ("include", "about AU: contact, customer policies, grievance redressal", r"^/about-us(/|$)"),
    ("include", "customer forms library", r"^/au-forms(/|$)"),
    ("exclude", "investor relations / corporate governance", r"investor|shareholder|annual-report|corporate-governance|"
                                                             r"board-of-directors|board-committee|(^|/|-)(agm|egm)(/|-|$)|"
                                                             r"financial-results|disclosure"),
    ("exclude", "corporate information (research, sustainability)", r"^/(research|sustainability)(/|$)"),
    ("exclude", "careers", r"career|job-opening|recruitment"),
    ("exclude", "form or application page", r"(^|/|-)forms?(/|-|$)|^/apply-now(/|$)|apply-online|application-form|lead-form"),
    ("exclude", "site utility page", r"sitemap|/search(/|$)|thank-you"),
    ("low", "blog", r"^/blogs?(/|$)"),
    ("low", "campaign / offer", r"campaign|/offers?(/|$)|-offer(s)?(/|-|$)|cashback-offer|festive"),
    ("low", "news / press / media", r"press-release|/news(/|$)|/media(/|$)|/events?(/|$)"),
]
_COMPILED = [(scope, reason, re.compile(rx, re.I)) for scope, reason, rx in RULES]


def scope_for(url: str) -> tuple[str, str]:
    """(scope, reason) for a URL."""
    path = urlparse(url).path or "/"
    for scope, reason, rx in _COMPILED:
        if rx.search(path):
            return scope, reason
    return "include", "core page"


def section_for(url: str) -> str:
    parts = [p for p in urlparse(url).path.split("/") if p]
    return parts[0] if parts else "(home)"