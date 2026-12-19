"""
Day 2, step 2 - fetch pages, extract their text, store a version only when the content changed.

    python -m ingest.crawl --reuse D:\\AU_Bank          # first load from the Dec 6 downloads (no internet needed)
    python -m ingest.crawl --limit 20                  # live fetch, a few pages to try
    python -m ingest.crawl                             # live fetch of all 'include' pages (~16 min at 1 req/s)
    python -m ingest.crawl --scope include,low         # also blogs/campaigns (~55 min more)
    python -m ingest.crawl --url https://www.au.bank.in/service-fee    # one page

For every page:
  fetch (or read the saved file) -> AEM extraction -> hash of the extracted text
  same hash as the latest version  -> 'unchanged' (only the timestamps move)
  new hash                         -> new row in page_versions, page marked changed
  redirect / 404 / error           -> recorded on the page and in crawl_errors
PDF links found on pages are added to `pages` (kind = 'pdf', scope = 'pending') for step 3, and the page -> PDF link
is recorded in `pdf_links` (replaced on every crawl, so links AU removes disappear).
"""

import argparse
import csv
import hashlib
import re
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

from core.common.dates import effective_date
from core.config import ROOT, load_settings
from ingest.compare import EXTRACTOR_VERSION, raw_hash
from ingest.extract import extract_page

RAW_DIR = ROOT / "data" / "raw"
SITE_HOST = "www.au.bank.in"
THIN_WORDS = 50


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def raw_name(url: str) -> str:
    path = urlparse(url).path.strip("/") or "home"
    return re.sub(r"[^A-Za-z0-9]+", "_", path)[:100].strip("_") + "__" + hashlib.md5(url.encode()).hexdigest()[:8] + ".html"


def pdf_links(page_url: str, links: list[str]) -> set[str]:
    out = set()
    for href in links or []:
        if href and ".pdf" in href.lower():
            full = urljoin(page_url, href.strip()).split("#")[0]
            if urlparse(full).scheme in ("http", "https"):
                out.add(full)
    return out


def process_html(url: str, html: str) -> dict:
    """Pure part of the pipeline (tested): extraction + hash + facts about the page."""
    md, info = extract_page(url, html)
    return {"text_md": md, "hash": text_hash(md), "title": info.get("title", ""), "breadcrumb": info.get("breadcrumb", ""),
            "words": info.get("words", 0), "thin": info.get("words", 0) < THIN_WORDS,
            "effective_date": effective_date(md), "pdfs": pdf_links(url, info.get("links", []))}


# ---------------- sources of HTML ----------------

def reuse_source(folder: Path):
    """The Dec 6 crawl: output/pages.csv + data/raw_html/. Yields (url, status, final_url, html|None, error, fetched_at)."""
    rows = {}
    with open(folder / "output" / "pages.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows[r["url"]] = r
    raw = folder / "data" / "raw_html"

    def get(url):
        r = rows.get(url)
        if not r:
            return None
        status = int(r["status"]) if (r.get("status") or "").isdigit() else None
        html, path = None, ""
        if r.get("file") and (raw / r["file"]).exists():
            path = str(raw / r["file"])
            html = (raw / r["file"]).read_text(encoding="utf-8", errors="replace")
        fetched = r.get("fetched_at") or None
        return {"status": status, "final_url": r.get("final_url", ""), "html": html, "raw_path": path,
                "error": r.get("error", ""), "fetched_at": fetched}
    return get


def robots_rules(fetcher, site_root: str):
    """The site's robots.txt, parsed. None when it can't be read (then nothing is skipped, as browsers do)."""
    from urllib.robotparser import RobotFileParser
    res = fetcher.get(site_root.rstrip("/") + "/robots.txt")
    if not res.ok:
        return None
    rp = RobotFileParser()
    rp.parse(res.body.decode("utf-8", errors="replace").splitlines())
    return rp


def live_source(settings):
    from ingest.fetcher import Fetcher
    fetcher = Fetcher(settings.user_agent, settings.crawl_delay_s)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rules = robots_rules(fetcher, settings.site_root)
    agent = settings.user_agent.split("/")[0]

    def get(url):
        if rules is not None and not rules.can_fetch(agent, url):     # the site's own crawler rules come first
            return {"status": None, "final_url": "", "html": None, "raw_path": "",
                    "error": "skipped: disallowed by robots.txt", "fetched_at": datetime.now(UTC).isoformat()}
        res = fetcher.get(url)
        html, path = None, ""
        if res.ok and "html" in res.content_type.lower():
            html = res.body.decode("utf-8", errors="replace")
            path = str(RAW_DIR / raw_name(url))
            Path(path).write_bytes(res.body)
        return {"status": res.status, "final_url": res.final_url, "html": html, "raw_path": path,
                "error": res.error, "fetched_at": datetime.now(UTC).isoformat()}
    get.close = fetcher.close
    return get


# ---------------- database ----------------

def save_result(conn, run_id: int, page_id: int, url: str, got: dict) -> str:
    """Write one page's outcome. Returns 'changed' | 'unchanged' | 'redirect' | 'failed' | 'thin'."""
    fetched = got["fetched_at"]
    final = got.get("final_url") or ""
    redirected = final and final.rstrip("/") != url.rstrip("/")
    if redirected and urlparse(final).netloc != SITE_HOST:
        conn.execute("UPDATE pages SET http_status = %s, redirect_to = %s, last_fetched = %s WHERE id = %s",
                     (got["status"], final, fetched, page_id))
        return "redirect"
    if not got.get("html"):
        err = got.get("error") or f"HTTP {got.get('status')}"
        conn.execute("UPDATE pages SET http_status = %s, last_fetched = %s, removed_at = CASE WHEN %s IN (404, 410) "
                     "THEN coalesce(removed_at, now()) ELSE removed_at END WHERE id = %s",
                     (got["status"], fetched, got["status"], page_id))
        conn.execute("INSERT INTO crawl_errors (crawl_run_id, url, error, http_status) VALUES (%s, %s, %s, %s)",
                     (run_id, url, err, got["status"]))
        return "failed"
    p = process_html(url, got["html"])
    latest = conn.execute("SELECT content_hash FROM page_versions WHERE page_id = %s ORDER BY fetched_at DESC, id DESC LIMIT 1",
                          (page_id,)).fetchone()
    changed = not latest or latest[0] != p["hash"]
    if changed:
        conn.execute("INSERT INTO page_versions (page_id, crawl_run_id, fetched_at, content_hash, text_md, raw_path, "
                     "raw_hash, extractor) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                     (page_id, run_id, fetched, p["hash"], p["text_md"], got["raw_path"], raw_hash(got["html"]),
                      f"html {EXTRACTOR_VERSION}"))
    conn.execute(
        """UPDATE pages SET http_status = %s, redirect_to = %s, title = %s, breadcrumb = %s, content_hash = %s,
               effective_date = %s, last_fetched = %s, last_success = %s,
               last_changed = CASE WHEN %s THEN %s ELSE last_changed END, removed_at = NULL
           WHERE id = %s""",
        (got["status"], final if redirected else None, p["title"], p["breadcrumb"], p["hash"], p["effective_date"],
         fetched, fetched, changed, fetched, page_id))
    record_pdf_links(conn, url, p["pdfs"], "page")
    if p["thin"]:
        return "thin"
    return "changed" if changed else "unchanged"


def record_pdf_links(conn, page_url: str, pdfs, via: str) -> None:
    """Replace this page's PDF links with the ones just found."""
    conn.execute("DELETE FROM pdf_links WHERE page_url = %s AND via = %s", (page_url, via))
    for pdf in pdfs:
        conn.execute("INSERT INTO pages (url, kind, scope) VALUES (%s, 'pdf', 'pending') ON CONFLICT (url) DO NOTHING", (pdf,))
        conn.execute("INSERT INTO pdf_links (pdf_url, page_url, via) VALUES (%s, %s, %s) "
                     "ON CONFLICT (pdf_url, page_url) DO UPDATE SET via = EXCLUDED.via, last_seen = now()",
                     (pdf, page_url, via))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reuse", type=Path, help="folder of the Dec 6 crawl (contains output/pages.csv and data/raw_html)")
    ap.add_argument("--scope", default=None, help="comma-separated scopes (default: include,low with --reuse; include live)")
    ap.add_argument("--limit", type=int, default=0, help="only the first N pages")
    ap.add_argument("--url", help="only this URL")
    args = ap.parse_args(argv)
    settings = load_settings()
    scopes = (args.scope or ("include,low" if args.reuse else "include")).split(",")

    from core.db import apply_schema, connect
    get = reuse_source(args.reuse) if args.reuse else live_source(settings)
    counts = {"changed": 0, "unchanged": 0, "thin": 0, "redirect": 0, "failed": 0, "not in Dec 6 crawl": 0}
    with connect(settings) as conn:
        apply_schema(conn)
        q = "SELECT id, url FROM pages WHERE kind = 'html' AND removed_at IS NULL AND scope = ANY(%s)"
        params: list = [scopes]
        if args.url:
            q, params = "SELECT id, url FROM pages WHERE url = %s", [args.url]
        pages = conn.execute(q + " ORDER BY scope, url", params).fetchall()
        if args.limit:
            pages = pages[:args.limit]
        if not pages:
            sys.exit("No pages selected - run 'python -m ingest.discover' first.")
        run_id = conn.execute("INSERT INTO crawl_runs (kind, urls_total, notes) VALUES (%s, %s, %s) RETURNING id",
                              ("reuse" if args.reuse else ("single_url" if args.url else "manual"), len(pages),
                               f"scopes={','.join(scopes)}")).fetchone()[0]
        conn.commit()
        print(f"Crawl run {run_id}: {len(pages)} pages ({', '.join(scopes)}) from "
              f"{'the Dec 6 files' if args.reuse else settings.site_root}")
        t0 = last_print = time.monotonic()
        from ingest.fetcher import BlockGuard, SiteRefusing
        guard = BlockGuard()
        for n, (page_id, url) in enumerate(pages, 1):
            got = get(url)
            try:
                guard.see(got.get("status") if got else 200)
            except SiteRefusing as e:
                conn.rollback()
                conn.execute("""UPDATE crawl_runs SET finished_at = now(), status = 'failed', notes = %s,
                                urls_fetched = %s, urls_failed = %s WHERE id = %s""",
                             (f"stopped: {e}"[:500], counts["changed"] + counts["unchanged"] + counts["thin"],
                              counts["failed"] + 1, run_id))
                conn.execute("INSERT INTO crawl_errors (crawl_run_id, url, error, http_status) VALUES (%s, %s, %s, %s)",
                             (run_id, url, "site refuses automated requests - crawl stopped", got.get("status")))
                conn.commit()
                if hasattr(get, "close"):
                    get.close()
                print(f"\nSTOPPED after {n} pages: {e}\nPages already read are saved; the rest keep their last good copy.", flush=True)
                sys.exit(3)    # partial: api.jobs.PARTIAL_EXIT - PDFs / re-index still run, last good copies kept
            if got is None:
                counts["not in Dec 6 crawl"] += 1
                continue
            try:
                outcome = save_result(conn, run_id, page_id, url, got)
            except Exception as e:                      # one bad page must not stop the crawl
                conn.rollback()
                conn.execute("INSERT INTO crawl_errors (crawl_run_id, url, error) VALUES (%s, %s, %s)",
                             (run_id, url, f"processing: {type(e).__name__}: {str(e)[:300]}"))
                outcome = "failed"
            counts[outcome] += 1
            conn.commit()                               # each page is saved as soon as it is done
            now = time.monotonic()
            if n % 25 == 0 or n == len(pages) or now - last_print >= 30:     # live crawls: ~1 page/s, show it moving
                last_print = now
                rate = n / max(now - t0, 1e-6)
                print(f"  {n}/{len(pages)}  " + ", ".join(f"{k} {v}" for k, v in counts.items() if v) +
                      f"  ({rate:.1f} pages/s)", flush=True)
        conn.execute("""UPDATE crawl_runs SET finished_at = now(), status = 'succeeded', urls_fetched = %s,
                        urls_changed = %s, urls_unchanged = %s, urls_failed = %s WHERE id = %s""",
                     (counts["changed"] + counts["unchanged"] + counts["thin"], counts["changed"] + counts["thin"],
                      counts["unchanged"], counts["failed"], run_id))
        pdfs = conn.execute("SELECT count(*) FROM pages WHERE kind = 'pdf'").fetchone()[0]
    if hasattr(get, "close"):
        get.close()
    print(f"\nDone. {counts['changed']} new or changed, {counts['unchanged']} unchanged, {counts['thin']} thin (< {THIN_WORDS} "
          f"words), {counts['redirect']} redirected off-site, {counts['failed']} failed, "
          f"{counts['not in Dec 6 crawl']} not in the Dec 6 crawl. PDF links known: {pdfs}.")


if __name__ == "__main__":
    main()