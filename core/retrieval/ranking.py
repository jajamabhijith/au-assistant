"""
Source priority and result selection (Fix 6), independent of where the index lives.

A chunk is a dict with at least: url, title, heading, kind ('text'|'table'|'faq'|'page'), content_type.
"""

import re

from core.common.text import word_set

RRF_K = 60               # standard Reciprocal Rank Fusion constant
MAX_PER_DOC = 4          # at most 4 chunks per page (each account on the fee page counts as its own page)

TYPE_WEIGHT = {"rates": 1.3, "charges": 1.2, "product": 1.15, "support": 1.15, "policy": 1.15,
               "partner product": 1.0, "legacy": 0.6, "blog": 0.5, "campaign": 0.5}
INTENT_BOOST = [
    (re.compile(r"\b(rate|rates|interest|byaj|byaaj|yield|ब्याज|दर)\b|%", re.I), "rates", 1.5),
    (re.compile(r"\b(fee|fees|charge|charges|chargeable|minimum balance|average monthly balance|amb|"
                r"penalty|shulk|शुल्क|चार्ज)\b", re.I), "charges", 1.3),
    (re.compile(r"\b(document|documents|kyc|id proof|address proof|proof|dastavez|दस्तावेज़)\b", re.I), "policy", 1.3),
]
NAME_BOOST = 1.4         # the product the question names
SEGMENT_PENALTY = 0.6    # bulk-deposit (>= 3 crore) or business pages, when the question doesn't ask for them (Dec 15)
BULK_PAGE = re.compile(r"bulk|amount\s+greater\s+than\s+or\s+equal\s+to\s+₹?\s*3\s*cr", re.I)
BULK_ASK = re.compile(r"\bbulk\b|\bcrores?\b|\bcr\b|non[-\s]?callable|callable", re.I)
GREEN_PAGE = re.compile(r"green|planet[-\s]?first", re.I)
GREEN_ASK = re.compile(r"green|planet\s*first|eco|sustainab|environment", re.I)
# Variants of the plain FD tables: non-callable (1 crore+) and monthly payout / monthly discounted - matched on the
# section heading, and on the URL/title of rate NOTICES ('domestic-non-callable-retail-fd-rates').
VARIANT_SECTION = re.compile(r"non[-\s]?callable|monthly[-\s]?(payout|discounted)", re.I)
VARIANT_ASK = re.compile(r"callable|monthly|payout|\bcrores?\b|\bcr\b|mahina|mahine|masik|मासिक", re.I)
# Foreign-currency (FCNR) deposits: matched on URL/title only - regular FD headings also say 'NRE/NRO'.
FCNR_PAGE = re.compile(r"fcnr|foreign[-\s]currency", re.I)
FCNR_ASK = re.compile(r"fcnr|foreign\s+currency|\bnri\b|\busd\b|dollar|\bgbp\b|pound|\beur\b|euro|\bcad\b|"
                      r"\baud\b|\bsgd\b|\bjpy\b|\bchf\b|\bhkd\b", re.I)
BUSINESS_PAGE = re.compile(r"/business-banking/|business[-\s]app|/business/|\bbusiness\b(?![-\s]+days?\b)|\bcorporate\b|"
                           r"\bcommercial\b|current[-\s]account", re.I)   # 'within 2 business days' is not business
BUSINESS_ASK = re.compile(r"\b(business|current\s+account|company|firm|corporate|commercial|msme|sme|merchant|"
                          r"proprietor|trade)\b", re.I)
HUB_BOOST = 1.5          # topic search ('FD', 'cards'): the topic's own main page (address = the topic) - Dec 17:
                         # a bare 'FD' was answered from the COVID Shield Deposit page and a blog
OTHER_ACCOUNT = 0.5      # fee chunks of a different account when the question names one
TABLE_BOOST = 1.4        # rate/fee question: the answer is in a table, not in the notes around it
TERMS_PENALTY = 0.6      # ... and "Terms and Conditions" text is rarely the answer

FEE_SUFFIX = " - Service Fees and Charges"
GENERIC = {"au", "small", "finance", "bank", "account", "accounts", "savings", "saving", "current", "salary",
           "credit", "debit", "card", "cards", "fixed", "deposit", "deposits", "loan", "loans", "and", "the",
           "of", "for", "a", "with", "banking", "personal", "business", "plus"}
FILLER = {"au", "small", "finance", "bank", "account", "accounts", "the", "of", "and", "for", "a", "with"}
ACCOUNT_TYPES = {"savings", "saving", "current", "salary"}


def product_name(chunk: dict) -> str:
    """The product a chunk is about: the account name on the fee page, otherwise the page title."""
    if FEE_SUFFIX in chunk.get("heading", ""):
        return chunk["heading"].split(FEE_SUFFIX)[0].split(" > ")[-1].strip()     # without any page heading above it
    title = re.sub(r"\s*\|.*$", "", chunk.get("title") or "").strip()
    return re.sub(r"\s*\((pdf|notice|form|document)\)$", "", title, flags=re.I).strip()   # 'Au ivy golf (PDF)' -> 'Au ivy golf'


def doc_key(chunk: dict) -> str:
    if FEE_SUFFIX in chunk.get("heading", ""):
        return chunk["url"] + "#" + product_name(chunk)
    return chunk["url"]


def name_matches(name: str, query: str) -> bool:
    """All specific words of the product name are in the query, and the account type agrees."""
    words, q = word_set(name), word_set(query)
    specific = words - GENERIC - FILLER
    if not specific or not specific <= q:
        return False
    return not (q & ACCOUNT_TYPES) or (words & ACCOUNT_TYPES) <= q


def names_product(chunk: dict, query: str) -> bool:
    if FEE_SUFFIX in chunk.get("heading", ""):
        return name_matches(product_name(chunk), query)
    slug = chunk["url"].rstrip("/").rsplit("/", 1)[-1].replace("-", " ")
    return name_matches(product_name(chunk), query) or name_matches(slug, query)


PLUS = re.compile(r"\+|\bplus\b", re.I)
PLUS_MISMATCH = 0.4      # Dec 19 (B224/B225): "Zenith" was answered with Zenith+ fees - 'plus' is generic for matching


def plus_mismatch(chunk: dict, query: str) -> bool:
    """The chunk is the other '+'/'Plus' variant of the product the question names ('Zenith' vs 'Zenith+').
    A question naming both ('Zenith and Zenith+') keeps both."""
    slug = chunk.get("url", "").rstrip("/").rsplit("/", 1)[-1].replace("-", " ")
    name = f"{product_name(chunk)} {slug}"
    base = word_set(PLUS.sub(" ", name)) - GENERIC - FILLER
    q_words = re.findall(r"[a-z0-9]+", query.lower())
    if not base or not base <= set(q_words):
        return False
    if any(q_words.count(w) >= 2 for w in base):          # both variants named
        return False
    return bool(PLUS.search(name)) != bool(PLUS.search(query))


def is_hub(chunk: dict, query_words: set[str]) -> bool:
    """The page's address names exactly the topic: '/fixed-deposits' for 'FD' (abbreviations already expanded)."""
    if chunk.get("content_type") in ("blog", "campaign", "legacy"):
        return False
    slug = word_set(chunk.get("url", "").rstrip("/").rsplit("/", 1)[-1].replace("-", " ")) - FILLER
    q = {w[:-1] if len(w) > 3 and w.endswith("s") and w not in ("savings", "plus") else w for w in query_words}
    return bool(slug) and slug <= q


def segment_penalty(chunk: dict, query: str) -> float:
    """Bulk-deposit (>= 3 crore), business, Green FD and FCNR pages answer a plain question with the wrong table -
    unless the question asks for them."""
    where = f"{chunk.get('url', '')} {chunk.get('title', '')} {chunk.get('heading', '')}"
    if BULK_PAGE.search(where) and not BULK_ASK.search(query):
        return SEGMENT_PENALTY
    if BUSINESS_PAGE.search(where) and not BUSINESS_ASK.search(query):
        return SEGMENT_PENALTY
    if GREEN_PAGE.search(where) and not GREEN_ASK.search(query):
        return SEGMENT_PENALTY                      # a plain 'FD' question means the regular FD tables
    if FCNR_PAGE.search(f"{chunk.get('url', '')} {chunk.get('title', '')}") and not FCNR_ASK.search(query):
        return SEGMENT_PENALTY                      # rupee FD question -> not the foreign-currency tables
    if VARIANT_SECTION.search(where) and not VARIANT_ASK.search(query):
        return SEGMENT_PENALTY                      # plain FD question -> not the non-callable / monthly-payout table
    return 1.0


def is_notice(chunk: dict) -> bool:
    return "/notice-board" in (chunk.get("url") or "") or "(notice)" in (chunk.get("title") or "")


def is_variant_table(chunk: dict, query: str) -> bool:
    """Rates/charges (or a rate notice) of a variant the question didn't ask about (Green, Bulk, Business, FCNR,
    non-callable, monthly payout)."""
    carries_rates = chunk.get("content_type") in ("rates", "charges") or is_notice(chunk)
    return carries_rates and segment_penalty(chunk, query) < 1.0


def is_business(chunk: dict, query: str) -> bool:
    """A business-banking chunk (Business app steps, current-account fee PDFs) for a question that isn't about
    business."""
    where = f"{chunk.get('url', '')} {chunk.get('title', '')} {chunk.get('heading', '')}"
    return bool(BUSINESS_PAGE.search(where)) and not BUSINESS_ASK.search(query)


def number_types(query: str) -> list[str]:
    """Which table types a question asks numbers from: ['rates'], ['charges'], both, or []."""
    return [ctype for p, ctype, _ in INTENT_BOOST if ctype in ("rates", "charges") and p.search(query)]


def priority(chunk: dict, query: str, named_accounts: set[str] | frozenset = frozenset(),
             topic_words: set[str] | None = None) -> float:
    w = TYPE_WEIGHT.get(chunk.get("content_type", ""), 1.0) * segment_penalty(chunk, query)
    if topic_words and is_hub(chunk, topic_words):
        w *= HUB_BOOST
    asks_numbers = bool(number_types(query))
    if asks_numbers and chunk.get("content_type") in ("rates", "charges"):
        if chunk.get("kind") == "table":
            w *= TABLE_BOOST
        elif re.search(r"terms\s*(and|&)\s*conditions", chunk.get("heading", "").split(" > ")[-1], re.I):
            w *= TERMS_PENALTY
    if named_accounts and FEE_SUFFIX in chunk.get("heading", "") and product_name(chunk) not in named_accounts:
        return w * OTHER_ACCOUNT
    for p, ctype, boost in INTENT_BOOST:
        if chunk.get("content_type") == ctype and p.search(query):
            w *= boost
    if plus_mismatch(chunk, query):
        return w * PLUS_MISMATCH
    if names_product(chunk, query):
        w *= NAME_BOOST
    return w


def rrf(*rankings: list) -> dict:
    """Reciprocal Rank Fusion: {id: score} from several ranked id lists (best first)."""
    fused: dict = {}
    for ranking in rankings:
        for r, cid in enumerate(ranking):
            fused[cid] = fused.get(cid, 0.0) + 1.0 / (RRF_K + r + 1)
    return fused


def select(chunks: dict, fused: dict, query: str, k: int, named_accounts=frozenset(), use_priority=True,
           topic_words: set[str] | None = None) -> list[tuple]:
    """chunks: {id: chunk}. Returns [(id, final score)] - priority-weighted, at most MAX_PER_DOC per document,
    without variant rate tables the question didn't ask for (when a plain table of that type is there)."""
    final = {cid: s * (priority(chunks[cid], query, named_accounts, topic_words) if use_priority else 1.0)
             for cid, s in fused.items()}
    # A plain table of the same type is among the candidates -> variant tables are left out entirely: shown to the
    # model, they get listed anyway (six FD types for '2 year FD') and their dates get mixed up (Dec 16).
    plain_types = {chunks[c].get("content_type") for c in final
                   if chunks[c].get("kind") == "table" and chunks[c].get("content_type") in ("rates", "charges")
                   and segment_penalty(chunks[c], query) == 1.0}
    # Business pages answer a retail question with the wrong steps (Business app for 'update my mobile number',
    # current-account fee PDFs for 'NEFT charges'): left out when a retail chunk of the same type is there.
    retail_types = {chunks[c].get("content_type") for c in final if not is_business(chunks[c], query)}
    # The question names one '+'/'Plus' variant and that variant is among the candidates -> the other variant is
    # left out entirely (Dec 19 re-run, B224: ranking Zenith+ lower still let its fee answer 'Tell me about Zenith').
    right_variant = any(names_product(chunks[c], query) and not plus_mismatch(chunks[c], query) for c in final)
    out, per_doc = [], {}
    for cid in sorted(final, key=lambda c: -final[c]):
        if use_priority and right_variant and plus_mismatch(chunks[cid], query):
            continue
        if use_priority and plain_types and is_variant_table(chunks[cid], query):
            continue
        if use_priority and is_business(chunks[cid], query) and chunks[cid].get("content_type") in retail_types:
            continue
        key = doc_key(chunks[cid])
        if use_priority and per_doc.get(key, 0) >= MAX_PER_DOC:
            continue
        per_doc[key] = per_doc.get(key, 0) + 1
        out.append((cid, final[cid]))
        if len(out) == k:
            break
    return out


def named_accounts(fee_accounts: list[str], query: str) -> set[str]:
    return {a for a in fee_accounts if name_matches(a, query)}