"""
Day 2, step 4 - duplicates: every piece of content is indexed once. Nothing is deleted; duplicates get
`canonical_url` (the copy we index) and `dup_reason`, and chunking skips them. Rebuilt from scratch each run.

    python -m ingest.dedup              # decide and save
    python -m ingest.dedup --dry-run    # only report

1. alias         a page that redirects to another page of the site    -> points to that page (if we have it)
2. same text     pages / PDFs whose extracted text is identical       -> one main copy (web page before PDF,
                 (PDFs: ignoring the title line made from the file name)
                                                                         'include' before 'low', shortest URL)
3. covered by    a kept PDF that adds nothing to the page that links  -> points to that page
   page          it (no new numbers, at most 1 new line)                 (conservative: any new fee/rate = kept)
Also: fills pages.extract_method (text | ocr) for PDFs read before that column existed, from the saved files.
"""

import argparse
import hashlib
import re
from collections import defaultdict
from pathlib import Path

from core.config import load_settings
from ingest.compare import as_reference, new_facts

SCOPE_RANK = {"include": 0, "low": 1}
MAX_NEW_LINES = 1            # 'covered by page': at most this many new lines ...
                             # ... and no new numbers at all


def norm(url: str) -> str:
    return (url or "").strip().rstrip("/").lower()


def main_copy(candidates: list[dict]) -> dict:
    """Which of several identical copies to index: web page > PDF, include > low, not a redirect, shortest URL."""
    return min(candidates, key=lambda c: (c["kind"] != "html", SCOPE_RANK.get(c["scope"], 9), bool(c["redirect_to"]),
                                          len(c["url"]), c["url"]))


def is_covered(facts: dict) -> bool:
    """A PDF adds nothing over its page: no new numbers and at most MAX_NEW_LINES new lines."""
    return not facts["numbers"] and len(facts["lines"]) <= MAX_NEW_LINES


def find_aliases(rows: list[dict]) -> dict[str, str]:
    """{alias url: target url} for same-site redirects whose target we also have."""
    by_norm = {norm(r["url"]): r["url"] for r in rows}
    out = {}
    for r in rows:
        t = r["redirect_to"]
        if t and "www.au.bank.in" in t and norm(t) != norm(r["url"]) and norm(t) in by_norm:
            out[r["url"]] = by_norm[norm(t)]
    return out


def find_same_text(rows: list[dict], skip: set[str]) -> dict[str, str]:
    """{copy url: main url} for groups of identical text (same content hash)."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        if r["url"] not in skip and r["content_hash"]:
            groups[r["content_hash"]].append(r)
    out = {}
    for copies in groups.values():
        if len(copies) > 1:
            main = main_copy(copies)
            out.update({c["url"]: main["url"] for c in copies if c is not main})
    return out


def body_hash(pdf_markdown: str) -> str:
    """A PDF's text without its first line ('# <title from the file name>'), so the same PDF under two names matches."""
    return hashlib.sha256(re.sub(r"\A# [^\n]*\n+", "", pdf_markdown or "").encode("utf-8")).hexdigest()


def load(conn) -> list[dict]:
    cols = ["id", "url", "kind", "scope", "redirect_to", "content_hash"]
    rows = conn.execute("""SELECT id, url, kind, scope, redirect_to, content_hash FROM pages
                           WHERE removed_at IS NULL AND content_hash IS NOT NULL
                             AND ((kind = 'html' AND scope IN ('include', 'low')) OR (kind = 'pdf' AND scope = 'include'))
                         """).fetchall()
    out = [dict(zip(cols, r, strict=True)) for r in rows]
    for r in out:                       # PDFs: compare the text without the title line (Dec 15)
        if r["kind"] == "pdf":
            r["content_hash"] = "pdf:" + body_hash(latest_text(conn, r["id"]))
    return out


def latest_text(conn, page_id: int) -> str:
    row = conn.execute("SELECT text_md FROM page_versions WHERE page_id = %s ORDER BY fetched_at DESC, id DESC LIMIT 1",
                       (page_id,)).fetchone()
    return row[0] if row else ""


def find_covered(conn, rows: list[dict], skip: set[str]) -> dict[str, tuple[str, dict]]:
    """{pdf url: (page url, facts)} for kept PDFs that add nothing over a customer page linking them."""
    pages = {r["url"]: r for r in rows if r["kind"] == "html" and r["scope"] == "include" and r["url"] not in skip}
    refs: dict[str, tuple] = {}
    out = {}
    for r in rows:
        if r["kind"] != "pdf" or r["url"] in skip:
            continue
        linking = [u for (u,) in conn.execute("SELECT page_url FROM pdf_links WHERE pdf_url = %s", (r["url"],))
                   if u in pages]
        if not linking:
            continue
        doc = latest_text(conn, r["id"])
        for u in linking:
            if u not in refs:
                refs[u] = as_reference(latest_text(conn, pages[u]["id"]))
            facts = new_facts(doc, refs[u])
            if facts["lines_total"] and is_covered(facts):
                out[r["url"]] = (u, facts)
                break
    return out


def backfill_methods(conn) -> int:
    """PDFs read before extract_method existed: decide text/ocr again from the saved file (no OCR needed).
    Only the first 5 pages are read - enough to tell a scan from a text PDF; progress every 50, saved as it goes."""
    import io
    import logging

    from pypdf import PdfReader

    from ingest.pdf_text import looks_scanned
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    rows = conn.execute("""SELECT DISTINCT ON (p.id) p.id, v.raw_path FROM pages p JOIN page_versions v ON v.page_id = p.id
                           WHERE p.kind = 'pdf' AND p.extract_method IS NULL AND v.raw_path <> ''
                           ORDER BY p.id, v.fetched_at DESC""").fetchall()
    done = 0
    print(f"\nFilling text/ocr for {len(rows)} PDFs from the saved files ...", flush=True)
    for n, (pid, path) in enumerate(rows, 1):
        f = Path(path)
        if f.exists():
            try:
                pages = [(p.extract_text() or "") for p in PdfReader(io.BytesIO(f.read_bytes())).pages[:5]]
                conn.execute("UPDATE pages SET extract_method = %s WHERE id = %s",
                             ("ocr" if looks_scanned(pages) else "text", pid))
                done += 1
            except Exception:
                pass
        if n % 50 == 0 or n == len(rows):
            conn.commit()
            print(f"  {n}/{len(rows)}", flush=True)
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    from core.db import apply_schema, connect
    with connect(load_settings()) as conn:
        apply_schema(conn)
        rows = load(conn)
        aliases = find_aliases(rows)
        same = find_same_text(rows, set(aliases))
        covered = find_covered(conn, rows, set(aliases) | set(same))
        n_html = sum(r["kind"] == "html" for r in rows)
        print(f"Indexable before: {len(rows)} ({n_html} web pages, {len(rows) - n_html} PDFs)")
        print(f"  alias (redirects to a page we have):   {len(aliases)}")
        print(f"  same text as another page / PDF:       {len(same)}")
        print(f"  PDF adds nothing over its page:        {len(covered)}")
        dups = len(aliases) + len(same) + len(covered)
        print(f"Indexable after:  {len(rows) - dups}")
        for label, items in (("alias", list(aliases.items())), ("same text", list(same.items())),
                             ("covered by page", [(k, v[0]) for k, v in covered.items()])):
            if items:
                print(f"\n{label} - examples:")
                for a, b in items[:5]:
                    print(f"  {a.replace('https://www.au.bank.in', '')}\n     -> {b.replace('https://www.au.bank.in', '')}")
        if args.dry_run:
            print("\n(dry run - nothing saved)")
            return
        conn.execute("UPDATE pages SET canonical_url = NULL, dup_reason = NULL WHERE canonical_url IS NOT NULL")
        for reason, mapping in (("alias", aliases), ("same text", same),
                                ("covered by page", {k: v[0] for k, v in covered.items()})):
            for url, main in mapping.items():
                conn.execute("UPDATE pages SET canonical_url = %s, dup_reason = %s WHERE url = %s", (main, reason, url))
        conn.commit()
        print("\nDuplicates saved.", flush=True)
        filled = backfill_methods(conn)
        conn.commit()
        methods = dict(conn.execute("SELECT coalesce(extract_method, 'unknown'), count(*) FROM pages "
                                    "WHERE kind = 'pdf' AND scope = 'include' AND content_hash IS NOT NULL "
                                    "GROUP BY 1").fetchall())
    print(f"Done. PDF read method filled for {filled} PDFs; kept PDFs by method: "
          + ", ".join(f"{k} {v}" for k, v in sorted(methods.items())))


if __name__ == "__main__":
    main()