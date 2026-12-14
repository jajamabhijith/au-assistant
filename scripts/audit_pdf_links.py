"""
Compare the PDF links found on Dec 6 (output/pdf_links.csv) with the PDF links in the database now,
and explain every link that is missing.

    python scripts/audit_pdf_links.py D:\\AU_Bank

Each Dec 6 PDF link falls in exactly one bucket:
  in the database now                 - found again by today's crawl
  same PDF, URL written differently   - e.g. %20 vs space, http vs https, different case
  only on excluded pages              - every page that linked it is scope 'exclude' (not crawled, by design)
  only on pages not crawled           - the linking pages are removed/redirected/failed
  MISSING from crawled pages          - a page we crawled linked it on Dec 6 but not now  <-- needs a look
"""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.config import load_settings  # noqa: E402
from core.db import connect  # noqa: E402


def norm(url: str) -> str:
    p = urlparse(unquote(url.strip()))
    return (p.netloc.lower().removeprefix("www.") + p.path).lower().rstrip("/")


def has_content(scope, removed, redirect, status) -> bool:
    """Crawled today and stored with content: include/low, not removed, not redirected off-site, HTTP 200."""
    off_site = bool(redirect) and urlparse(redirect).netloc.lower() != "www.au.bank.in"
    return scope in ("include", "low") and not removed and not off_site and status == 200


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python scripts/audit_pdf_links.py D:\\AU_Bank")
    src = Path(sys.argv[1]) / "output" / "pdf_links.csv"
    found_on = defaultdict(set)
    with open(src, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            found_on[r["pdf_url"]].add(r["found_on_page"])
    print(f"Dec 6: {len(found_on)} unique PDF links, found on {len({p for s in found_on.values() for p in s})} pages")

    with connect(load_settings()) as conn:
        now = {u for (u,) in conn.execute("SELECT url FROM pages WHERE kind = 'pdf'")}
        pages = {u: (scope, removed, redirect, status) for u, scope, removed, redirect, status in conn.execute(
            "SELECT url, scope, removed_at IS NOT NULL, redirect_to, http_status FROM pages WHERE kind = 'html'")}
    now_norm = {norm(u) for u in now}
    print(f"Now:   {len(now)} PDF links in the database\n")

    buckets, examples = Counter(), defaultdict(list)
    by_excluded_reason = Counter()
    for pdf, srcs in found_on.items():
        if pdf in now:
            b = "in the database now"
        elif norm(pdf) in now_norm:
            b = "same PDF, URL written differently"
        else:
            scopes = [pages.get(s, ("unknown",))[0] for s in srcs]
            crawled = [s for s in srcs if s in pages and has_content(*pages[s])]
            if all(sc == "exclude" for sc in scopes):
                b = "only on excluded pages"
                for s in srcs:
                    by_excluded_reason[urlparse(s).path.split("/")[1] if urlparse(s).path.count("/") else s] += 1
            elif not crawled:
                b = "only on pages not crawled (removed / redirected / failed)"
            else:
                b = "MISSING from crawled pages"
        buckets[b] += 1
        if len(examples[b]) < 8:
            examples[b].append((pdf, sorted(srcs)[0]))

    order = ["in the database now", "same PDF, URL written differently", "only on excluded pages",
             "only on pages not crawled (removed / redirected / failed)", "MISSING from crawled pages"]
    for b in order:
        print(f"{buckets[b]:>6}  {b}")
    print(f"{sum(buckets.values()):>6}  total (Dec 6)")
    if by_excluded_reason:
        print("\nExcluded sections that link those PDFs (links counted per page):")
        for sec, n in by_excluded_reason.most_common(8):
            print(f"  {n:>6}  /{sec}")
    for b in order[1:]:
        if examples[b]:
            print(f"\nExamples - {b}:")
            for pdf, page in examples[b]:
                print(f"  {pdf}\n      on {page}")
    extra = len(now - set(found_on))
    print(f"\nNew since Dec 6 (in the database, not in the Dec 6 list): {extra}")


if __name__ == "__main__":
    main()