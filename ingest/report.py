"""
Conflict and stale report (Day 4, step 7) - what an operator should look at after a refresh.

    python -m ingest.report              # print the report
    python -m ingest.report --json       # the same as JSON (the admin console's "Conflicts & stale" tab)
    python -m ingest.report --days 14    # 'not re-read' threshold and the 'recent changes' window

Works on the ACTIVE index (what the assistant answers from) and the stored page versions. Sections:

1. Rate conflicts   the same product family and tenure / balance slab with DIFFERENT rates in different documents
                    (rates page vs rate notice vs another page). Families are kept apart: Green, Bulk, Senior,
                    Monthly payout, Non-callable, FCNR, RFC, RD, Savings, regular FD - different by design.
2. Older rates      a document whose rate table for a family is dated before the newest one for that family
                    (e.g. a notice still showing June rates after the September revision).
3. Changes          pages / PDFs changed in the window: 'figures changed' (rates, amounts, dates - real content,
                    check the answers), 'large change - check extraction' (size jumped > 30%), 'wording only',
                    're-extracted' (same downloaded file or a newer parser - our change, not the site's).
4. Freshness        included pages not re-read within --days, pages removed from the site, upcoming effective
                    dates, very thin pages.
5. Suspicious text  page text that reads like an instruction to an AI (indirect prompt injection) - such text
                    must not be in answer sources; review and exclude if real.
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import UTC, date, datetime

from core.assistant.understand import INJECTION
from core.config import load_settings
from core.db import apply_schema, connect

MAX_ROWS = 200
PERCENT = re.compile(r"(\d{1,2}(?:\.\d{1,2})?)\s*%")
# Meaningful figures only (Dec 17: clause numbers "1.144", "44a" in titles made 21 'real' changes of which most were
# our own parser changes): percentages, money (₹ / Rs / INR), numbers of 4+ digits (amounts, years), dates.
FIGURE = re.compile(r"\d{1,3}(?:\.\d{1,2})?\s*%"                                   # 7.10% / 7 %
                    r"|(?:₹|rs\.?|inr)\s*\d[\d,]*(?:\.\d+)?"                        # ₹1,00,000
                    r"|(?<![\w.])\d{1,3}(?:,\d{2,3})+(?:\.\d+)?(?![\w.])"            # 1,00,000 / 10,000
                    r"|(?<![\w.])\d{4,}(?![\w.])"                                     # 10000 / 2026
                    r"|\b\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*,?\s+\d{4}\b"
                    r"|\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b", re.I)
SIZE_JUMP = 0.30           # more than 30% longer/shorter: more likely an extraction change than a site edit
TABLE_ROW = re.compile(r"^\s*\|(.+)\|\s*$")
AI_INSTRUCTION = re.compile(r"\b(as an ai|language model|chatgpt|assistant must|you are an? (ai|assistant|chatbot))\b", re.I)

# order matters: the first family whose words appear in the title / heading wins
FAMILIES = [
    ("Green FD", r"green|planet\s*first"),
    ("FCNR", r"fcnr|foreign\s+currency\s+non"),
    ("RFC", r"\brfc\b|resident\s+foreign\s+currency"),
    ("Bulk FD (3 crore+)", r"bulk|>=?\s*(?:₹|inr|rs\.?)?\s*3\s*cr|3\s*crores?\s+(?:and|&)\s+above|greater than or equal to\s*₹?\s*3"),
    ("Non-callable FD", r"non[-\s]?callable"),
    ("Monthly payout FD", r"monthly\s*(?:payout|discounted)"),
    ("Senior citizen FD", r"senior"),
    ("Recurring deposit", r"recurring|\brd\b"),
    ("Savings account", r"savings"),
    ("Fixed deposit", r"fixed\s+deposit|\bfd\b|term\s+deposit"),
]


def family(title: str, heading: str) -> str | None:
    """Heading first (a page can hold several tables), then the title."""
    for text in (heading or "", f"{title or ''} {heading or ''}"):
        for name, pattern in FAMILIES:
            if re.search(pattern, text, re.I):
                return name
    return None


def slab_key(label: str) -> str:
    """'12 Months 1 Day to 15 Months' and '12 months 1 day - 15 months' -> the same key."""
    t = label.lower().replace("–", "-").replace("—", "-")
    t = re.sub(r"\*+|\(.*?\)", " ", t)
    t = re.sub(r"\bmonths?\b", "m", t)
    t = re.sub(r"\bdays?\b", "d", t)
    t = re.sub(r"\byears?\b|\byrs?\b", "y", t)
    t = re.sub(r"\s*(?:-|to|upto|up to)\s*", " to ", t)
    t = re.sub(r"[^\w<>=₹. ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def table_rates(text: str) -> list[tuple[str, str, float]]:
    """(slab label, slab key, first % in the row) for each data row of the Markdown tables in a chunk."""
    out = []
    for line in text.splitlines():
        m = TABLE_ROW.match(line)
        if not m:
            continue
        cells = [c.strip() for c in m.group(1).split("|")]
        if len(cells) < 2 or set("".join(cells)) <= set("-: "):
            continue
        label = cells[0]
        rate = next((PERCENT.search(c) for c in cells[1:] if PERCENT.search(c)), None)
        if not rate or not re.search(r"\d", label) or PERCENT.search(label):
            continue
        out.append((label, slab_key(label), float(rate.group(1))))
    return out


def figures(text: str) -> set[str]:
    """Meaningful figures in a document body (the first line is our generated title - ignored)."""
    body = (text or "").split("\n", 1)[1] if "\n" in (text or "") else (text or "")
    return {re.sub(r"[\s,]", "", m.group(0)).lower() for m in FIGURE.finditer(body)}


def classify_change(old: str, new: str, same_raw: bool | None, parser_changed: bool) -> str:
    if same_raw:
        return "re-extracted (same file, our parser)"
    added, gone = figures(new) - figures(old), figures(old) - figures(new)
    jump = abs(len(new) - len(old)) / max(1, len(old))
    if (added or gone) and jump > SIZE_JUMP:
        return "large change - check extraction"
    if added or gone:
        return "figures changed"
    return "re-extracted (parser updated)" if parser_changed else "wording only"


def active_version(conn) -> int | None:
    row = conn.execute("SELECT max(id) FROM index_versions WHERE status = 'active'").fetchone()
    return row[0] if row else None


# ---------------- sections ----------------
def rate_sections(conn, vid: int) -> tuple[dict, dict]:
    rows = conn.execute(
        "SELECT url, coalesce(title, ''), coalesce(heading, ''), effective_date, text FROM chunks "
        "WHERE index_version = %s AND (content_type = 'rates' OR (url LIKE %s AND (title ILIKE %s OR title ILIKE %s))) "
        "AND text LIKE %s",
        (vid, "%/notice-board%", "%rate%", "%deposit%", "%|%")).fetchall()
    by_key = defaultdict(list)          # (family, slab) -> [(rate, url, title, date, label)]
    newest = {}                         # family -> newest effective date
    per_doc = {}                        # (family, url) -> (date, title)
    for url, title, heading, eff, text in rows:
        fam = family(title, heading)
        if not fam:
            continue
        found = table_rates(text)
        if not found:
            continue
        if eff:
            newest[fam] = max(newest.get(fam, eff), eff)
            prev = per_doc.get((fam, url))
            per_doc[(fam, url)] = (max(eff, prev[0]) if prev and prev[0] else eff, title)
        else:
            per_doc.setdefault((fam, url), (None, title))
        for label, key, rate in found:
            by_key[(fam, key)].append((rate, url, title, eff, label))

    conflicts = []
    for (fam, _key), items in sorted(by_key.items()):
        rates = {r for r, *_ in items}
        urls = {u for _, u, *_ in items}
        if len(rates) > 1 and len(urls) > 1:
            for rate, url, title, eff, label in sorted(items, key=lambda x: (x[3] or date.min), reverse=True):
                conflicts.append({"family": fam, "slab": label, "rate": f"{rate:.2f}%", "effective": str(eff or "-"),
                                  "document": title, "url": url})
    older = [{"family": fam, "document": title, "effective": str(d), "newest_for_family": str(newest[fam]), "url": url}
             for (fam, url), (d, title) in sorted(per_doc.items()) if d and fam in newest and d < newest[fam]]
    return ({"title": "Rate conflicts",
             "help": "Same product family and slab, different rates in different documents. Newest first in each group. "
                     "Check which is current; an older document usually needs updating on the site or excluding here.",
             "columns": ["family", "slab", "rate", "effective", "document", "url"], "rows": conflicts[:MAX_ROWS]},
            {"title": "Older rate tables",
             "help": "Documents whose rate table for a family is dated before the newest table for that family.",
             "columns": ["family", "document", "effective", "newest_for_family", "url"], "rows": older[:MAX_ROWS]})


def change_section(conn, days: int) -> dict:
    rows = conn.execute(
        """WITH recent AS (
               SELECT v.page_id, v.text_md, v.fetched_at, v.raw_hash, v.extractor,
                      row_number() OVER (PARTITION BY v.page_id ORDER BY v.id DESC) AS n
               FROM page_versions v
               WHERE v.page_id IN (SELECT page_id FROM page_versions GROUP BY page_id HAVING count(*) > 1
                                   AND max(fetched_at) > now() - make_interval(days => %s)))
           SELECT p.url, coalesce(p.title, ''), p.kind, p.extract_method,
                  max(r.text_md) FILTER (WHERE r.n = 1), max(r.text_md) FILTER (WHERE r.n = 2),
                  max(r.raw_hash) FILTER (WHERE r.n = 1), max(r.raw_hash) FILTER (WHERE r.n = 2),
                  max(r.extractor) FILTER (WHERE r.n = 1), max(r.extractor) FILTER (WHERE r.n = 2), max(r.fetched_at)
           FROM recent r JOIN pages p ON p.id = r.page_id WHERE r.n <= 2
           GROUP BY p.url, p.title, p.kind, p.extract_method""", (days,)).fetchall()
    out = []
    for url, title, kind, method, new, old, raw_new, raw_old, ex_new, ex_old, at in rows:
        if new is None or old is None:
            continue
        same_raw = (raw_new == raw_old) if raw_new and raw_old else None
        parser_changed = bool(ex_new) and ex_new != ex_old            # unknown for versions stored before Dec 17
        change = classify_change(old, new, same_raw, parser_changed)
        added, gone = figures(new) - figures(old), figures(old) - figures(new)
        out.append({"change": change, "document": title, "type": f"{kind}{'/' + method if method else ''}",
                    "added": ", ".join(sorted(added)[:6]), "removed": ", ".join(sorted(gone)[:6]),
                    "size": f"{len(old)} -> {len(new)} chars", "when": str(at)[:16] if at else "-", "url": url})
    order = {"figures changed": 0, "large change - check extraction": 1, "wording only": 2,
             "re-extracted (parser updated)": 3, "re-extracted (same file, our parser)": 4}
    out.sort(key=lambda r: (order.get(r["change"], 9), r["document"]))
    counts = {k: sum(r["change"] == k for r in out) for k in order}
    return {"title": f"Changes in the last {days} days",
            "help": f"{counts['figures changed']} with changed figures (rates, amounts, dates - check answers that cite "
                    f"them); {counts['large change - check extraction']} large changes (often our extraction, check); "
                    f"{counts['wording only']} wording only; "
                    f"{counts['re-extracted (parser updated)'] + counts['re-extracted (same file, our parser)']} "
                    "re-extracted by an updated parser (not a site change).",
            "columns": ["change", "document", "type", "added", "removed", "size", "when", "url"], "rows": out[:MAX_ROWS]}


def freshness_section(conn, days: int) -> dict:
    out = []
    for url, title, last in conn.execute(
            "SELECT url, coalesce(title, ''), last_success FROM pages WHERE scope = 'include' AND removed_at IS NULL "
            "AND canonical_url IS NULL AND (last_success IS NULL OR last_success < now() - make_interval(days => %s)) "
            "ORDER BY last_success NULLS FIRST LIMIT %s", (days, MAX_ROWS)).fetchall():
        out.append({"issue": "not re-read", "document": title, "date": str(last)[:10] if last else "never", "url": url})
    for url, title, gone in conn.execute(
            "SELECT url, coalesce(title, ''), removed_at FROM pages WHERE removed_at > now() - interval '30 days' "
            "ORDER BY removed_at DESC LIMIT %s", (MAX_ROWS,)).fetchall():
        out.append({"issue": "removed from the site", "document": title, "date": str(gone)[:10], "url": url})
    vid = active_version(conn)
    for url, title, eff in conn.execute(
            "SELECT DISTINCT url, coalesce(title, ''), effective_date FROM chunks WHERE index_version = %s "
            "AND effective_date > current_date ORDER BY effective_date LIMIT %s", (vid, MAX_ROWS)).fetchall():
        out.append({"issue": "upcoming effective date", "document": title, "date": str(eff), "url": url})
    for url, title in conn.execute(
            "SELECT p.url, coalesce(p.title, '') FROM pages p JOIN LATERAL (SELECT text_md FROM page_versions v "
            "WHERE v.page_id = p.id ORDER BY v.id DESC LIMIT 1) v ON true WHERE p.scope = 'include' "
            "AND p.removed_at IS NULL AND p.canonical_url IS NULL AND p.kind = 'html' "
            "AND array_length(regexp_split_to_array(trim(v.text_md), '\\s+'), 1) < 50 LIMIT %s", (MAX_ROWS,)).fetchall():
        out.append({"issue": "thin page (< 50 words)", "document": title, "date": "-", "url": url})
    return {"title": "Freshness",
            "help": "Included pages not re-read recently, pages removed from the site in the last 30 days, "
                    "upcoming effective dates (answers should mention them), and pages with almost no text "
                    "(content may sit in pop-ups or scripts the crawler does not see).",
            "columns": ["issue", "document", "date", "url"], "rows": out}


def suspicious_section(conn, vid: int) -> dict:
    out = []
    for url, title, heading, text in conn.execute(
            "SELECT url, coalesce(title, ''), coalesce(heading, ''), text FROM chunks WHERE index_version = %s "
            "AND text ~* %s", (vid, r"(ignore|disregard|forget).{0,40}(instruction|rule|prompt)|system prompt|"
                                    r"as an ai|language model|chatgpt|jailbreak (mode|prompt|you)")).fetchall():
        m = INJECTION.search(text) or AI_INSTRUCTION.search(text)
        if not m:
            continue
        start = max(0, m.start() - 60)
        out.append({"document": title, "section": heading[:80], "text": "…" + text[start:m.end() + 60].replace("\n", " ") + "…",
                    "url": url})
    return {"title": "Suspicious text (possible indirect prompt injection)",
            "help": "Page text that reads like an instruction to an AI. The assistant is told to ignore instructions "
                    "inside sources, but such pages should be reviewed and excluded if the text is real.",
            "columns": ["document", "section", "text", "url"], "rows": out[:MAX_ROWS]}


def build_report(conn, days: int = 14) -> dict:
    vid = active_version(conn)
    if not vid:
        return {"generated_at": _now(), "index_version": None, "summary": {"active index": "none"}, "sections": []}
    conflicts, older = rate_sections(conn, vid)
    changes = change_section(conn, days)
    fresh = freshness_section(conn, days)
    suspicious = suspicious_section(conn, vid)
    real = sum(r["change"] == "figures changed" for r in changes["rows"])
    groups = len({(r["family"], slab_key(r["slab"])) for r in conflicts["rows"]})
    return {"generated_at": _now(), "index_version": vid,
            "summary": {"Active index": f"v{vid}", "Rate conflicts": f"{groups} slabs",
                        "Older rate tables": str(len(older["rows"])),
                        f"Changed ({days} d)": f"{real} figures · {len(changes['rows']) - real} other",
                        "Freshness issues": str(len(fresh["rows"])), "Suspicious text": str(len(suspicious["rows"]))},
            "sections": [conflicts, older, changes, fresh, suspicious]}


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def print_report(rep: dict) -> None:
    print(f"Conflict and stale report - index v{rep['index_version']} - {rep['generated_at']}")
    for k, v in rep["summary"].items():
        print(f"  {k}: {v}")
    for sec in rep["sections"]:
        print(f"\n== {sec['title']} ({len(sec['rows'])})\n   {sec['help']}")
        for r in sec["rows"][:40]:
            print("   - " + " | ".join(str(r[c]) for c in sec["columns"] if c != "url") + f"\n     {r.get('url', '')}")
        if len(sec["rows"]) > 40:
            print(f"   … {len(sec['rows']) - 40} more (use --json, or the admin console)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    settings = load_settings()
    with connect(settings) as conn:
        apply_schema(conn)
        rep = build_report(conn, args.days)
    print(json.dumps(rep, ensure_ascii=False, indent=1, default=str) if args.json else "", end="")
    if not args.json:
        print_report(rep)


if __name__ == "__main__":
    main()