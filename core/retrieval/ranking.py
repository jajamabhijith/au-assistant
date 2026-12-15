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
        return chunk["heading"].split(FEE_SUFFIX)[0].strip()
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


def priority(chunk: dict, query: str, named_accounts: set[str] | frozenset = frozenset()) -> float:
    w = TYPE_WEIGHT.get(chunk.get("content_type", ""), 1.0)
    asks_numbers = any(p.search(query) for p, ctype, _ in INTENT_BOOST if ctype in ("rates", "charges"))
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


def select(chunks: dict, fused: dict, query: str, k: int, named_accounts=frozenset(), use_priority=True) -> list[tuple]:
    """chunks: {id: chunk}. Returns [(id, final score)] - priority-weighted, at most MAX_PER_DOC per document."""
    final = {cid: s * (priority(chunks[cid], query, named_accounts) if use_priority else 1.0) for cid, s in fused.items()}
    out, per_doc = [], {}
    for cid in sorted(final, key=lambda c: -final[c]):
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