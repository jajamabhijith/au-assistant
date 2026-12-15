"""
Grounded answers (Day 3, step 4): the checks and building blocks used by the LangGraph nodes (core/assistant/graph.py):
evidence gate -> generate -> verify citations, numbers and dates -> output mask.

    answer(understanding, searcher, llm) -> Answer          # convenience wrapper around the graph

1. evidence   no sources, or nothing close enough by meaning or keywords -> fixed 'not found' reply (no model call)
2. generate   prototype SYSTEM_PROMPT (11 rules) + sources S1..S8 with context headers -> main model;
              the model also suggests 2-3 follow-up questions on a last 'FOLLOW-UPS:' line
3. verify     citations: unknown [S#] removed; sources renumbered 1..n in the order they are cited
              numbers & dates: every rate, fee, amount and date in the answer must appear in the sources given
              (or in the question); if not -> one retry telling the model which figures are unsupported;
              still unsupported -> fixed 'could not verify' reply with the pages (never a guessed number)
4. mask       personal data masked again on the way out (the bank's own contacts allowed)
"""

import re
from dataclasses import dataclass, field
from datetime import date

from core.answering.prompts import SYSTEM_PROMPT, answer_user_message, format_sources
from core.answering.replies import reply
from core.common.dates import MONTHS
from ingest.compare import numbers

SOURCE_TOKENS = 3800         # sources sent to the model (Groq free tier: 8,000 tokens per request incl. the answer)
ANSWER_TOKENS = 1800
MIN_SIMILARITY = 0.60        # best meaning match below this and no keyword hit in the top sources -> 'not found'
ALLOWED_NUMBERS = {"1800", "1200", "0101", "24", "7", "365"}     # customer care, 'AU 0101' app, 24x7, 365 days
FOLLOW_UPS_RULE = ("\n\nAfter your answer, on a NEW last line, write 'FOLLOW-UPS:' and then 2 or 3 short questions the user "
                   "may ask next about the same topic, separated by ' | ', in the reply language. Only questions the "
                   "SOURCES can answer.")
# every way the model writes a citation: [S1]  【S1】  [S1, S3]  [S1][S2]  (S1)  [ S 1 ]
CITE_GROUP = re.compile(r"[\[【(]\s*S\s*\d+(?:\s*[,;]\s*S?\s*\d+)*\s*[\]】)]")
CITE = re.compile(r"\[S(\d+)\]")
SOURCES_LINE = re.compile(r"^[ \t*_]*(sources?|references?|citations?|स्रोत)[ \t*_]*:?[ \t*_]*([\[\]\d\s|,;]*)$\n?",
                          re.I | re.M)
DATE_TEXT = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
                       r"\.?,?\s+(20\d\d)\b", re.I)


@dataclass
class Answer:
    text: str
    status: str                                   # answered | not_found | unverified | guarded | error
    sources: list[dict] = field(default_factory=list)      # cited sources, renumbered: n, title, url, date
    follow_ups: list[str] = field(default_factory=list)
    search_query: str = ""
    model: str = ""
    tokens_in: int = 0
    tokens_out: int = 0
    timings_ms: dict = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)        # e.g. 'unsupported numbers: 7.75%' - for logs/admin
    index_version: int | None = None
    route: str = "answer"
    actions: list[dict] = field(default_factory=list)       # buttons: {label, url, kind: link | call}


# ---------- helpers ----------
def clean_title(title: str) -> str:
    return re.sub(r"\s*[|–-]\s*AU Small Finance Bank.*$", "", title or "").strip() or "AU Bank page"


def source_card(n: int, s: dict) -> dict:
    d = s.get("effective_date") or s.get("checked_date")
    return {"n": n, "title": clean_title(s.get("title")), "url": s["url"],
            "date": d.isoformat() if isinstance(d, date) else d,
            "date_kind": "effective" if s.get("effective_date") else "checked"}


def est_tokens(text: str) -> int:
    """Rough token count: ~3.2 characters per token for this mix of English, tables, numbers and ₹."""
    return int(len(text) / 3.2) + 1


def within_budget(sources: list[dict], budget: int = SOURCE_TOKENS) -> list[dict]:
    """Sources in rank order until the budget is used (always the first 2): big rate tables can't overflow a request."""
    out, used = [], 0
    for s in sources:
        t = est_tokens(s.get("header", "") + s.get("text", "")) + 30
        if len(out) >= 2 and used + t > budget:
            continue                      # a smaller source further down may still fit
        out.append(s)
        used += t
    return out


def enough_evidence(sources: list[dict]) -> bool:
    if not sources:
        return False
    best = max((s.get("similarity") or 0.0 for s in sources), default=0.0)
    return best >= MIN_SIMILARITY or any(s.get("keyword_rank") for s in sources[:3])


ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\u2060\ufeff]")


def normalise_citations(text: str) -> str:
    """【S1】 / [S1, S3] / (S2) / [<zero-width space>S5] -> [S1] / [S1][S3] / [S2] / [S5]"""
    text = ZERO_WIDTH.sub("", text)
    return CITE_GROUP.sub(lambda m: "".join(f"[S{n}]" for n in re.findall(r"\d+", m.group(0))), text)


def split_follow_ups(text: str) -> tuple[str, list[str]]:
    m = re.search(r"\n\s*\**FOLLOW[-‐‑‒–— ]?UPS?\**\s*:\s*(.+)\s*$", text, re.I | re.S)
    if not m:
        return text.strip(), []
    qs = [q.strip(" -•*\t\n") for q in re.split(r"\s*\|\s*|\n", m.group(1)) if q.strip(" -•*\t\n")]
    return text[:m.start()].strip(), [q for q in qs if len(q) > 3][:3]


def renumber(text: str, n_sources: int, urls: list[str] | None = None) -> tuple[str, list[int]]:
    """[S5] ... [S2] ... [S5] -> [1] ... [2] ... [1]; unknown numbers removed; sources from the same page (same URL,
    e.g. two account tables of the fee page) share one number. Returns (text, original indexes used, one per page)."""
    urls = urls or [str(i) for i in range(1, n_sources + 1)]
    order: list[int] = []            # first source index per page, in citation order
    pages: list[str] = []

    def sub(m):
        k = int(m.group(1))
        if not 1 <= k <= n_sources:
            return ""
        page = urls[k - 1]
        if page not in pages:
            pages.append(page)
            order.append(k)
        return f"[{pages.index(page) + 1}]"
    text = CITE.sub(sub, text)
    text = re.sub(r"(\[\d+\])(\s*\1)+", r"\1", text)          # [1][1] -> [1]
    text = re.sub(r"[ \t]{2,}", " ", text)                       # gap left by a removed citation
    return re.sub(r"[ \t]+([.,;:])", r"\1", text), order


def dates_in(text: str) -> set[str]:
    out = set()
    for d, mon, y in DATE_TEXT.findall(text):
        try:
            out.add(date(int(y), MONTHS[mon[:3].lower()], int(d)).isoformat())
        except ValueError:
            pass
    return out


def unsupported(answer_text: str, sources: list[dict], question: str) -> list[str]:
    """Numbers and dates in the answer that appear in none of the sources (nor the question)."""
    body = CITE.sub("", answer_text)
    src_text = "\n".join(f"{s.get('header', '')}\n{s.get('url', '')}\n{s.get('text', '')}" for s in sources)

    def plain(ns):                    # '7.25%' and a table cell '7.25' under 'Rate (%)' are the same figure
        return {n.rstrip("%") for n in ns}
    allowed = plain(numbers(src_text) | numbers(question)) | ALLOWED_NUMBERS
    bad = sorted(n for n in numbers(body) if n.rstrip("%") not in allowed)
    src_dates = dates_in(src_text) | {str(s.get(k)) for s in sources for k in ("effective_date", "checked_date") if s.get(k)}
    bad += sorted(d for d in dates_in(body) - src_dates)
    return bad


# ---------- the answer ----------
def fixed(kind: str, u, sources: list[dict] | None = None, status: str | None = None, **extra) -> Answer:
    text = reply(kind, u.language)
    cards = [source_card(n, s) for n, s in enumerate((sources or [])[:3], 1)]
    if cards:
        text += "\n\n" + reply("closest", u.language) + "\n" + "\n".join(f"- {c['title']}: {c['url']}" for c in cards)
    return Answer(text=text, status=status or kind, sources=cards, search_query=u.search_query, **extra)


def generate(llm, u, sources: list[dict], model: str | None, extra_note: str = ""):
    user = answer_user_message(format_sources(sources), u.reply_in, u.search_query, u.masked) + extra_note
    return llm.chat([{"role": "system", "content": SYSTEM_PROMPT + FOLLOW_UPS_RULE}, {"role": "user", "content": user}],
                    model=model, max_tokens=ANSWER_TOKENS, temperature=0.1, reasoning="low")


def answer(u, searcher, llm, model: str | None = None) -> Answer:
    """One answer for an already-understood message (no routing): runs the LangGraph pipeline (core/assistant/graph.py)
    from the route step. Kept for tests and simple callers; the assistant itself uses core/assistant/pipeline.py."""
    from core.assistant.graph import build, run
    return run(build(llm, searcher, router=None, model=model), u=u)[1]