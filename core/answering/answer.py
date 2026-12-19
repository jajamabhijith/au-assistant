"""
Grounded answers (Day 3, step 4): the checks and building blocks used by the LangGraph nodes (core/assistant/graph.py):
evidence gate -> generate -> verify citations, numbers and dates -> output mask.

    answer(understanding, searcher, llm) -> Answer          # convenience wrapper around the graph

1. evidence   no sources, or nothing close enough by meaning or keywords -> fixed 'not found' reply (no model call)
2. generate   SYSTEM_PROMPT (12 rules, from the prototype) + sources S1..S8 with context headers -> main model;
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

from core.answering.prompts import active_system_prompt, answer_user_message, format_sources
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
CITE_ONE = r"(?:source\s*)?S\s*\d+(?:\s*†[^\]】)]*)?"          # S1, Source S1, S1†L7-L9
CITE_SEP = r"(?:\s*(?:[,;/&]|[‐‑‒–—-]|\band\b)\s*)"             # S1, S3 / S1-S4 / S1‑S4 / S1 and S3
CITE_GROUP = re.compile(r"[\[【(]\s*" + CITE_ONE + r"(?:" + CITE_SEP + r"(?:" + CITE_ONE + r"|\d+))*\s*[\]】)]", re.I)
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
    if any(s.get("across_accounts") for s in sources):     # rows of >= 3 account tables matched the charge words
        return True
    return best >= MIN_SIMILARITY or any(s.get("keyword_rank") for s in sources[:3])


ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\u2060\ufeff]")


def normalise_citations(text: str) -> str:
    """【S1】 / [S1, S3] / 【S1‑S4‑S3】 / (S2) / [<zero-width space>S5] -> [S1] / [S1][S3] / [S1][S4][S3] / [S2] / [S5]
    (a dash joins the numbers it shows; it is not read as a range)."""
    text = ZERO_WIDTH.sub("", text)
    text = re.sub(r"(?<=[\s–—-])S(\d{1,2})\b(?=\s*$)", r"[S\1]", text, flags=re.M)    # '... 7.60% – S1' at line end
    def one(m):
        inner = re.sub(r"†[^,;\]】)]*", "", m.group(0))          # drop '†L7-L9' line markers
        return "".join(f"[S{n}]" for n in re.findall(r"\d+", inner))
    return CITE_GROUP.sub(one, text)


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


def derived(found: set[str]) -> set[str]:
    """Figures that safely follow from a source figure (Dec 15, eval run 2):
    +-1 boundaries ('above 10,000' -> 10,001; 'less than 60 months' -> 59), years <-> months (2 -> 24),
    lakh / crore <-> rupees (5 lakh -> 500000; 1 crore -> 10000000). Everything else must be in the sources."""
    out = set(found)
    for n in found:
        try:
            v = float(n)
        except ValueError:
            continue
        if v.is_integer():
            i = int(v)
            out |= {str(i - 1), str(i + 1)}
            if 0 < i <= 10:
                out.add(str(i * 12))
            if i % 12 == 0 and i:
                out.add(str(i // 12))
        for factor in (100_000, 10_000_000):
            out.add(f"{v * factor:.0f}")
            if v >= factor and (v / factor) == round(v / factor, 2):
                out.add(f"{v / factor:g}")
    return out


AMOUNT_WORD = re.compile(r"(\d+(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr)\b", re.I)


def amount_words(text: str) -> set[str]:
    """'1 Lakh' -> 100000, '3 Cr' -> 30000000 (single digits count here: '1 lakh' is an amount, not a list item)."""
    out = set()
    for n, unit in AMOUNT_WORD.findall(text):
        factor = 100_000 if unit.lower().startswith("la") else 10_000_000
        out |= {f"{float(n) * factor:.0f}", f"{float(n):g}"}
    return out


def context(text: str, needle: str, width: int = 40) -> str:
    """The words around a flagged figure, for the notes ('... (≈ 21 months) ...')."""
    plain = CITE.sub("", text)
    i = plain.find(needle) if needle in plain else plain.find(needle.rstrip("%"))
    if i < 0:
        return needle
    return "..." + plain[max(0, i - width):i + len(needle) + width].replace("\n", " ") + "..."


PHONE = re.compile(r"\b1800[\s\-‐‑–]?\d{2,4}[\s\-‐‑–]?\d{3,5}\b")


def digits(text: str) -> str:
    return re.sub(r"\D", "", text)


def unsupported(answer_text: str, sources: list[dict], question: str) -> list[str]:
    """Numbers, dates and toll-free numbers in the answer that appear in none of the sources (nor the question)."""
    body = CITE.sub("", answer_text)
    src_text = "\n".join(f"{s.get('header', '')}\n{s.get('url', '')}\n{s.get('text', '')}" for s in sources)
    known_phones = {digits(p) for p in PHONE.findall(src_text + " " + question)} | {"180012001200"}
    bad_phones = sorted({p for p in PHONE.findall(body) if digits(p) not in known_phones})

    def plain(ns):                    # '7.25%' and a table cell '7.25' under 'Rate (%)' are the same figure
        return {n.rstrip("%") for n in ns}
    allowed = derived(plain(numbers(src_text) | numbers(question)) | amount_words(src_text + " " + question)) \
        | ALLOWED_NUMBERS
    bad = sorted(n for n in numbers(body) if n.rstrip("%") not in allowed)
    src_dates = dates_in(src_text) | {str(s.get(k)) for s in sources for k in ("effective_date", "checked_date") if s.get(k)}
    bad += sorted(d for d in dates_in(body) - src_dates)
    return bad_phones + bad


RATE_FIGURE = re.compile(r"(?<![\d.])(\d{1,2}\.\d{1,2})\s*%")


def table_name(src: dict) -> str:
    parts = [p.strip() for p in (src.get("heading") or "").split(" > ") if p.strip()]
    return parts[-1] if parts else clean_title(src.get("title") or "")


def date_mixups(answer_text: str, sources: list[dict]) -> list[dict]:
    """Rates quoted from rate TABLES with different effective dates, where the answer does not give each table's own
    date (Dec 19, B002: 7.90% senior 'effective 1 Sept' - the senior table is 10 June). A rate is tied to a table
    only when no other quoted table has the same figure. [] when everything is fine."""
    tables = [x for x in sources if x.get("kind") == "table" and x.get("content_type") in ("rates", "charges")
              and x.get("effective_date")]
    body = CITE.sub("", answer_text)
    figures = list(dict.fromkeys(RATE_FIGURE.findall(body)))
    used: dict[str, dict] = {}
    for fig in figures:
        holders = [t for t in tables if re.search(rf"(?<![\d.]){re.escape(fig)}(?!\d)", t.get("text", ""))]
        if len({str(t["effective_date"]) for t in holders}) == 1:
            t = holders[0]
            used.setdefault(str(t["effective_date"]), {"date": str(t["effective_date"]), "table": table_name(t),
                                                       "figures": []})["figures"].append(fig)
    if len(used) < 2:
        return []
    said = dates_in(body)
    return [u for d, u in sorted(used.items()) if d not in said]            # tables whose own date is missing


def date_note(mixups: list[dict]) -> str:
    """'7.90% is from "Senior Citizen FD rates" (effective 10 Jun 2026)' - for the retry and the repair."""
    def nice(d: str) -> str:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
            return d
        x = date.fromisoformat(d)
        return f"{x.day} {x:%b %Y}"                       # not %-d: Windows has no '-' flag
    return "; ".join(f"{', '.join(f + '%' for f in m['figures'][:3])} from \"{m['table']}\" (effective {nice(m['date'])})"
                     for m in mixups)


# Page artefacts the model sometimes copies (Dec 17): Cloudflare's masked email "[email protected]" and our
# internal source labels ("as per the table in S8") - removed in code, the prompt alone did not stop them.
PROTECTED_EMAIL = re.compile(r"\[?\s*email\s*(?:&#160;|\s)*protected\s*\]?", re.I)
LEAKED_LABEL = re.compile(r"\s*\(?\b(?:in|from|see|per|as per(?: the table in)?|source)\s+S[1-8]\b\)?", re.I)
LABEL_LIST = re.compile(r"\s*\(?[^()\n,.]{0,25}?\bS[1-8](?:\s*(?:,|and|aur|&)\s*S[1-8]\b)+[^()\n,.]{0,30}\)?", re.I)
BARE_LABEL = re.compile(r"(?<![\[\w-])S[1-8](?![\]\w-])")        # our labels are S1..S8 only


LOOP_NGRAM = 8            # the same 8 words ...
LOOP_TIMES = 5            # ... 5+ times = the model is looping (real lists differ in their names)
DUP_MARK = re.compile(r"\s*\((?:duplicate|repeat(?:ed)?)\)", re.I)


def looped(text: str) -> bool:
    """The model got stuck repeating itself ('Current Account – Samriddhi (duplicate), ...' until the token limit)."""
    if DUP_MARK.search(text or "") and len(DUP_MARK.findall(text)) >= 3:
        return True
    w = re.findall(r"\w+", (text or "").lower())
    counts: dict[tuple, int] = {}
    for i in range(len(w) - LOOP_NGRAM + 1):
        g = tuple(w[i:i + LOOP_NGRAM])
        counts[g] = counts.get(g, 0) + 1
        if counts[g] >= LOOP_TIMES:
            return True
    return False


def collapse_repeats(text: str) -> str:
    """Last resort for a loop: drop '(duplicate)' marks, repeated items inside a line and repeated lines.
    A line cut off by the token limit (no full stop, '|' or ']' at the end) is dropped."""
    out, seen_lines = [], set()
    lines = (text or "").splitlines()
    for n, line in enumerate(lines):
        line = DUP_MARK.sub("", line)
        for sep in (", ", "; "):
            parts = line.split(sep)
            if len(parts) > 3:
                kept, seen = [], set()
                for p in parts:
                    k = re.sub(r"\W+", " ", p.lower()).strip()
                    if k and k not in seen:
                        seen.add(k)
                        kept.append(p)
                line = sep.join(kept)
        key = re.sub(r"\W+", " ", line.lower()).strip()
        if key and key in seen_lines:
            continue
        if n == len(lines) - 1 and key and not re.search(r"[.!?|\])】:]\s*$", line):
            continue
        seen_lines.add(key)
        out.append(line)
    return "\n".join(out).strip()


def scrub(text: str) -> str:
    """Remove copied page artefacts and leftover internal labels from the final answer text."""
    lines = []
    for line in text.split("\n"):
        if PROTECTED_EMAIL.search(line):
            line = PROTECTED_EMAIL.sub("the email address on the linked page", line)
        line = LEAKED_LABEL.sub("", line)
        # a list of labels ('jaise S1, S2, S3 me dikhaya gaya hai' - B306) carries no meaning without the label: drop
        # the whole parenthesis / list; a single bare label still becomes 'the source'
        line = LABEL_LIST.sub("", line)
        line = BARE_LABEL.sub("the source", line)
        lines.append(line)
    return "\n".join(lines)


# Repair: after the retry still has unconfirmed figures, drop just the lines / sentences / table rows that carry
# them and keep the rest - if enough confirmed, cited content is left (Dec 17: one invented 'Form 16' example threw
# away an otherwise correct, cited documents answer).
MIN_KEEP_SHARE = 0.5         # at least half of the answer's text must survive the repair


def drop_unsupported(answer_text: str, sources: list[dict], question: str) -> tuple[str, int]:
    """(repaired text, pieces dropped). Table rows and list items are dropped whole; other lines sentence by sentence.
    Headers of a table are never dropped (its rows are checked one by one)."""
    def bad(piece: str) -> bool:
        return bool(unsupported(piece, sources, question))

    out, dropped = [], 0
    for line in answer_text.split("\n"):
        stripped = line.strip()
        if not stripped or not bad(stripped):
            out.append(line)
            continue
        if stripped.startswith("|") or re.match(r"^([-*•]|\d+[.)])\s", stripped):
            dropped += 1                                  # a table row / list item: drop it whole
            continue
        parts = re.split(r"(?<=[.!?।])\s+", line)
        kept = [p for p in parts if not bad(p)]
        dropped += len(parts) - len(kept)
        if kept:
            out.append(" ".join(kept))
    return "\n".join(out).strip(), dropped


def repaired(answer_text: str, sources: list[dict], question: str) -> str | None:
    """The repaired answer when it is clean, still cited and keeps enough of the original; otherwise None."""
    text, dropped = drop_unsupported(answer_text, sources, question)
    plain = len(CITE.sub("", answer_text).strip()) or 1
    if not dropped or unsupported(text, sources, question) or not CITE.search(text):
        return None
    return text if len(CITE.sub("", text).strip()) / plain >= MIN_KEEP_SHARE else None


# ---------- the answer ----------
def fixed(kind: str, u, sources: list[dict] | None = None, status: str | None = None, **extra) -> Answer:
    text = reply(kind, u.language)
    pages, seen = [], set()                          # up to 3 distinct pages (no repeated links)
    for s in sources or []:
        if s["url"] not in seen:
            seen.add(s["url"])
            pages.append(s)
    cards = [source_card(n, s) for n, s in enumerate(pages[:3], 1)]
    if cards:
        text += "\n\n" + reply("closest", u.language) + "\n" + "\n".join(f"- {c['title']}: {c['url']}" for c in cards)
    return Answer(text=text, status=status or kind, sources=cards, search_query=u.search_query, **extra)


def generate(llm, u, sources: list[dict], model: str | None, extra_note: str = ""):
    from core.answering.slabs import slab_notes
    notes = slab_notes(f"{u.masked} {u.search_query}", sources)          # slab facts computed in code
    user = answer_user_message(format_sources(sources), u.reply_in, u.search_query, u.masked) + notes + extra_note
    system = active_system_prompt()[0]                                   # built-in or the admin-activated version
    return llm.chat([{"role": "system", "content": system + FOLLOW_UPS_RULE}, {"role": "user", "content": user}],
                    model=model, max_tokens=ANSWER_TOKENS, temperature=0.1, reasoning="low")


def answer(u, searcher, llm, model: str | None = None) -> Answer:
    """One answer for an already-understood message (no routing): runs the LangGraph pipeline (core/assistant/graph.py)
    from the route step. Kept for tests and simple callers; the assistant itself uses core/assistant/pipeline.py."""
    from core.assistant.graph import build, run
    return run(build(llm, searcher, router=None, model=model), u=u)[1]