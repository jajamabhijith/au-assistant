"""
Day 2, step 3 - PDFs: classify every PDF link, download the useful ones, extract text (OCR for scanned ones),
store versions exactly like pages (same hash-based change detection).

    python -m ingest.pdfs --classify-only        # decide which PDFs to keep; no downloads
    python -m ingest.pdfs --limit 10             # classify, then download and extract 10 PDFs to try
    python -m ingest.pdfs                        # all kept PDFs (~1 per second)
    python -m ingest.pdfs --url <pdf url>        # one PDF
    python -m ingest.pdfs --missing              # only kept PDFs with no stored text yet (failed / stopped runs)
    python -m ingest.pdfs --garbled              # only kept PDFs whose stored text is garbled -> read again (OCR)
    add --no-redirects to skip reading the AU sub-sites that some pages redirect to (offline)

Before classifying, pages that redirect to another AU site (sr.au.bank.in, vbsr..., e.g. forex-card-rates ->
sr.au.bank.in/forex-rates-card) are read once, and the AU PDFs linked there count as linked from the original page.
That is how the forex card margin schedule is found - no hand-made seed list.
"""

import argparse
import re
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote, urljoin, urlparse, urlunparse

from core.common.dates import effective_date
from core.config import ROOT, load_settings
from ingest.compare import EXTRACTOR_VERSION, raw_hash
from ingest.crawl import raw_name, record_pdf_links, text_hash
from ingest.pdf_text import pdf_to_markdown
from ingest.pdf_types import decide, language_copies_to_skip, repair_url

RAW_PDF = ROOT / "data" / "raw" / "pdf"


def safe_url(url: str) -> str:
    """Repair one-slash links, encode spaces etc. but keep existing %20 as is (Dec 6: double-encoding gave 404s)."""
    p = urlparse(repair_url(url))
    return urlunparse(p._replace(path=quote(p.path, safe="/%:@()+,;=")))


HREF = re.compile(r"""href\s*=\s*["']([^"'#]+?\.pdf(?:\?[^"'#]*)?)(?:#[^"']*)?["']""", re.I)


def au_pdf_links(base_url: str, html: str) -> set[str]:
    """PDF links on a page that point to an AU site (www.au.bank.in, assets.au.bank.in ...)."""
    out = set()
    for href in HREF.findall(html):
        full = urljoin(base_url, href.strip())
        if (urlparse(full).hostname or "").endswith("au.bank.in"):
            out.add(full)
    return out


def harvest_redirect_targets(conn, settings) -> int:
    """Pages that redirect to another AU site: read that site's page once, record its AU PDF links.
    Quick and forgiving: 15 s timeout, 1 retry, each distinct target read once, progress printed."""
    from ingest.fetcher import Fetcher
    rows = conn.execute("""SELECT url, redirect_to FROM pages WHERE kind = 'html' AND removed_at IS NULL
                           AND redirect_to LIKE 'https://%.au.bank.in%'
                           AND redirect_to NOT LIKE 'https://www.au.bank.in%'""").fetchall()
    targets = sorted({t for _, t in rows})
    print(f"Redirect targets: {len(rows)} pages redirect to {len(targets)} other AU pages; reading them ...", flush=True)
    fetcher = Fetcher(settings.user_agent, settings.crawl_delay_s, retries=1, timeout_s=15)
    links_of: dict[str, set[str]] = {}
    for n, target in enumerate(targets, 1):
        res = fetcher.get(target)
        links_of[target] = (au_pdf_links(res.final_url or target, res.body.decode("utf-8", errors="ignore"))
                            if res.ok else set())
        status = f"{len(links_of[target])} PDF links" if res.ok else f"skipped ({res.error})"
        print(f"  {n}/{len(targets)}  {target[:80]}  -> {status}", flush=True)
    fetcher.close()
    for url, target in rows:
        record_pdf_links(conn, url, links_of.get(target, set()), "redirect target")
    conn.commit()
    return sum(len(v) for v in links_of.values())


def classify(conn) -> Counter:
    if not conn.execute("SELECT 1 FROM pdf_links LIMIT 1").fetchone():
        print("WARNING: no page -> PDF links recorded yet. Run 'python -m ingest.crawl --reuse D:\\AU_Bank' first.")
    rows = conn.execute("""SELECT p.id, p.url, coalesce(array_agg(DISTINCT src.scope) FILTER (WHERE src.id IS NOT NULL), '{}')
                           FROM pages p
                           LEFT JOIN pdf_links l ON l.pdf_url = p.url
                           LEFT JOIN pages src ON src.url = l.page_url AND src.removed_at IS NULL
                           WHERE p.kind = 'pdf' GROUP BY p.id, p.url""").fetchall()
    skip_copies = language_copies_to_skip(url for _, url, _ in rows)
    counts = Counter()
    for pid, url, scopes in rows:
        d = decide(url, set(scopes), skip_copies)
        conn.execute("UPDATE pages SET scope = %s, content_type = %s, title = %s WHERE id = %s",   # title: always the rules'

                     (d["scope"], d["content_type"], d["title"], pid))
        counts[(d["scope"], d["pdf_type"])] += 1
    conn.commit()
    return counts


def report(counts: Counter) -> None:
    by = Counter()
    for (scope, _), n in counts.items():
        by[scope] += n
    print(f"PDF links: {sum(counts.values())}  ->  keep {by['include']}, catalogue {by['catalogue']}, skip {by['exclude']}")
    label = {"include": "keep", "catalogue": "list", "exclude": "skip"}
    order = {"include": 0, "catalogue": 1, "exclude": 2}
    for (scope, t), n in sorted(counts.items(), key=lambda x: (order[x[0][0]], -x[1])):
        print(f"  {label[scope]:<5} {n:>5}  {t}")
    print("  (keep = downloaded and read; list = catalogue entry with a download link, not downloaded; skip = ignored)")


def save(conn, run_id, page_id, url, status, body, info_md, fetched) -> str:
    md, info = info_md
    h = text_hash(md)
    latest = conn.execute("SELECT content_hash FROM page_versions WHERE page_id = %s ORDER BY fetched_at DESC, id DESC LIMIT 1",
                          (page_id,)).fetchone()
    changed = not latest or latest[0] != h
    path = ""
    if changed:
        RAW_PDF.mkdir(parents=True, exist_ok=True)
        path = str(RAW_PDF / raw_name(url).replace(".html", ".pdf"))
        Path(path).write_bytes(body)
        conn.execute("INSERT INTO page_versions (page_id, crawl_run_id, fetched_at, content_hash, text_md, raw_path, "
                     "raw_hash, extractor) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                     (page_id, run_id, fetched, h, md, path, raw_hash(body), f"pdf {EXTRACTOR_VERSION}"))
    conn.execute("""UPDATE pages SET http_status = %s, content_hash = %s, effective_date = %s, last_fetched = %s,
                        last_success = %s, last_changed = CASE WHEN %s THEN %s ELSE last_changed END, removed_at = NULL,
                        extract_method = %s
                    WHERE id = %s""", (status, h, effective_date(md), fetched, fetched, changed, fetched, info["method"],
                                       page_id))
    return info["method"] + (" (changed)" if changed else " (unchanged)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--classify-only", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--url")
    ap.add_argument("--missing", action="store_true", help="only kept PDFs that have no stored text yet")
    ap.add_argument("--garbled", action="store_true", help="only kept PDFs whose stored text is garbled (read again)")
    ap.add_argument("--no-redirects", action="store_true", help="don't read the AU sub-sites pages redirect to")
    args = ap.parse_args(argv)
    settings = load_settings()

    from core.db import apply_schema, connect
    from core.providers import make_ocr
    from ingest.fetcher import Fetcher
    with connect(settings) as conn:
        apply_schema(conn)
        if not args.no_redirects:
            harvest_redirect_targets(conn, settings)
        report(classify(conn))
        if args.classify_only:
            return
        q = "SELECT id, url, title FROM pages WHERE kind = 'pdf' AND scope = 'include' AND removed_at IS NULL"
        params: list = []
        if args.missing:
            q += " AND NOT EXISTS (SELECT 1 FROM page_versions v WHERE v.page_id = pages.id)"
        if args.url:
            q, params = "SELECT id, url, title FROM pages WHERE url = %s", [args.url]
        pdfs = conn.execute(q + " ORDER BY url", params).fetchall()
        if args.garbled:
            from ingest.pdf_text import garbled
            latest = dict(conn.execute("""SELECT DISTINCT ON (page_id) page_id, text_md FROM page_versions
                                          ORDER BY page_id, fetched_at DESC, id DESC""").fetchall())
            pdfs = [p for p in pdfs if p[0] in latest and garbled(re.sub(r"(?m)^#+ .*$", "", latest[p[0]]))]
            print(f"\nGarbled stored text: {len(pdfs)} kept PDFs -> reading them again (garbled text layer -> OCR)")
            for _, url, _ in pdfs:
                print(f"  {url}")
        pdfs = pdfs[: args.limit or None]
        run_id = conn.execute("INSERT INTO crawl_runs (kind, urls_total, notes) VALUES ('pdf', %s, 'PDF download + text/OCR') "
                              "RETURNING id", (len(pdfs),)).fetchone()[0]
        conn.commit()
        try:
            ocr = make_ocr(settings)
        except Exception as e:
            ocr = None
            print(f"OCR not available ({e}); scanned PDFs will be stored as 'scanned, no OCR'")
        fetcher = Fetcher(settings.user_agent, settings.crawl_delay_s)
        counts, t0 = Counter(), time.monotonic()
        from ingest.fetcher import BlockGuard, SiteRefusing
        guard = BlockGuard()
        print(f"\nCrawl run {run_id}: downloading {len(pdfs)} PDFs")
        for n, (pid, url, title) in enumerate(pdfs, 1):
            res = fetcher.get(safe_url(url))
            fetched = datetime.now(UTC)
            try:
                guard.see(res.status)
            except SiteRefusing as e:
                conn.rollback()
                conn.execute("UPDATE crawl_runs SET finished_at = now(), status = 'failed', notes = %s, urls_failed = %s "
                             "WHERE id = %s", (f"stopped: {e}"[:500], counts["failed"] + 1, run_id))
                conn.commit()
                fetcher.close()
                print(f"\nSTOPPED after {n} PDFs: {e}\nPages already read are saved; the rest keep their last good copy.", flush=True)
                sys.exit(3)    # partial: api.jobs.PARTIAL_EXIT - PDFs / re-index still run, last good copies kept
            try:
                if not res.ok or not res.body.startswith(b"%PDF"):
                    err = res.error or ("not a PDF" if res.ok else f"HTTP {res.status}")
                    conn.execute("UPDATE pages SET http_status = %s, last_fetched = %s, removed_at = CASE WHEN %s IN (404, 410) "
                                 "THEN coalesce(removed_at, now()) ELSE removed_at END WHERE id = %s",
                                 (res.status, fetched, res.status, pid))
                    conn.execute("INSERT INTO crawl_errors (crawl_run_id, url, error, http_status) VALUES (%s, %s, %s, %s)",
                                 (run_id, url, err, res.status))
                    outcome = "failed"
                else:
                    outcome = save(conn, run_id, pid, url, res.status, res.body,
                                   pdf_to_markdown(res.body, title or "PDF", ocr), fetched)
            except Exception as e:
                conn.rollback()
                conn.execute("INSERT INTO crawl_errors (crawl_run_id, url, error) VALUES (%s, %s, %s)",
                             (run_id, url, f"processing: {type(e).__name__}: {str(e)[:300]}"))
                outcome = "failed"
            counts[outcome] += 1
            conn.commit()
            if n % 25 == 0 or n == len(pdfs):
                print(f"  {n}/{len(pdfs)}  " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) +
                      f"  ({(time.monotonic() - t0) / n:.1f}s per PDF)", flush=True)
        fetcher.close()
        ok = sum(v for k, v in counts.items() if k != "failed")
        conn.execute("UPDATE crawl_runs SET finished_at = now(), status = 'succeeded', urls_fetched = %s, "
                     "urls_changed = %s, urls_failed = %s WHERE id = %s",
                     (ok, sum(v for k, v in counts.items() if "(changed)" in k), counts["failed"], run_id))
    print("\nDone. " + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())))


if __name__ == "__main__":
    main()