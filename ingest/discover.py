"""
Day 2, step 1 - discovery: read the sitemaps, decide each URL's scope, record every URL in `pages`.
Nothing is downloaded here except the sitemap files themselves.

    python -m ingest.discover                                  # fetch the live sitemaps
    python -m ingest.discover --from-dir D:\\AU_Bank\\data\\sitemaps   # use saved sitemap files (*.xml)
    python -m ingest.discover --dry-run                        # report only, don't write to the database

A URL that was in an earlier sitemap but is gone now is marked removed (removed_at), not deleted,
so its history stays and the admin console can show it.
"""

import argparse
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path

from core.common.classify import content_type
from core.config import load_settings
from ingest.scope import scope_for, section_for

SITEMAP_URLS = ["{root}/sitemap.xml", "{root}/blog-sitemap.xml"]
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def parse_sitemap(xml: bytes, source: str) -> tuple[list[dict], list[str]]:
    """Returns (urls, child sitemap URLs). Handles both <urlset> and <sitemapindex>."""
    root = ET.fromstring(xml)
    if root.tag == NS + "sitemapindex":
        return [], [(e.findtext(NS + "loc") or "").strip() for e in root.findall(NS + "sitemap") if e.findtext(NS + "loc")]
    out = []
    for e in root.findall(NS + "url"):
        loc = (e.findtext(NS + "loc") or "").strip()
        if loc:
            out.append({"url": loc, "lastmod": (e.findtext(NS + "lastmod") or "").strip() or None, "sitemap": source})
    return out, []


def parse_lastmod(value: str | None):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def fetch_live(settings) -> list[dict]:
    import httpx
    headers = {"User-Agent": settings.user_agent, "Accept": "application/xml,text/xml,*/*;q=0.8"}
    todo = [u.format(root=settings.site_root) for u in SITEMAP_URLS]
    seen, rows = set(), []
    with httpx.Client(headers=headers, timeout=60, follow_redirects=True) as client:
        while todo:
            url = todo.pop(0)
            if url in seen:
                continue
            seen.add(url)
            r = client.get(url)
            if r.status_code in (401, 403, 429):
                record_failure(settings, url, r.status_code)
                sys.exit(f"{url} answered {r.status_code} ({'rate limit' if r.status_code == 429 else 'refused'}): the site "
                         "blocks automated requests from this network. We do not work around that. Use saved sitemaps "
                         "(--from-dir, or REFRESH_DISCOVER_ARGS for the admin refresh), or ask the bank to allow-list the "
                         "crawler (its User-Agent and IP) for production.")
            r.raise_for_status()
            urls, children = parse_sitemap(r.content, url.rsplit("/", 1)[-1])
            rows += urls
            todo += children
            print(f"  {url}: {len(urls)} URLs" + (f", {len(children)} child sitemaps" if children else ""))
    return rows


def record_failure(settings, url: str, status: int) -> None:
    """A failed sitemap read shows up in the admin console (crawl runs + failures), not only in a log."""
    try:
        from core.db import connect
        with connect(settings) as conn:
            run_id = conn.execute("INSERT INTO crawl_runs (kind, status, finished_at, urls_failed, notes) "
                                  "VALUES ('discover', 'failed', now(), 1, %s) RETURNING id",
                                  (f"sitemap refused (HTTP {status})",)).fetchone()[0]
            conn.execute("INSERT INTO crawl_errors (crawl_run_id, url, error, http_status) VALUES (%s, %s, %s, %s)",
                         (run_id, url, "sitemap refused - site blocks automated requests", status))
            conn.commit()
    except Exception as e:                       # the database being down must not hide the real error
        print(f"  (could not record the failure: {type(e).__name__})")


def read_dir(folder: Path) -> list[dict]:
    rows = []
    for f in sorted(folder.glob("*.xml")):
        urls, children = parse_sitemap(f.read_bytes(), f.name)
        rows += urls
        print(f"  {f.name}: {len(urls)} URLs" + (f" (index of {len(children)} sitemaps - not followed offline)" if children else ""))
    return rows


def classify(rows: list[dict]) -> list[dict]:
    """De-duplicate URLs and add kind, scope, reason, section, content type."""
    by_url = {}
    for r in rows:
        url = r["url"].strip()
        if url in by_url:
            continue
        scope, reason = scope_for(url)
        by_url[url] = {**r, "url": url, "kind": "pdf" if url.lower().split("?")[0].endswith(".pdf") else "html",
                       "scope": scope, "reason": reason, "section": section_for(url), "content_type": content_type(url),
                       "lastmod": parse_lastmod(r.get("lastmod"))}
    return list(by_url.values())


def save(settings, pages: list[dict]) -> dict:
    from core.db import connect
    urls = [p["url"] for p in pages]
    with connect(settings) as conn:
        before = {u for (u,) in conn.execute("SELECT url FROM pages WHERE kind = 'html'")}
        run_id = conn.execute("INSERT INTO crawl_runs (kind, urls_total, notes) VALUES ('discover', %s, %s) RETURNING id",
                              (len(pages), "sitemap discovery")).fetchone()[0]
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO pages (url, kind, scope, content_type, lastmod)
                   VALUES (%(url)s, %(kind)s, %(scope)s, %(content_type)s, %(lastmod)s)
                   ON CONFLICT (url) DO UPDATE SET scope = EXCLUDED.scope, content_type = EXCLUDED.content_type,
                       lastmod = EXCLUDED.lastmod, removed_at = NULL""", pages)
        removed = conn.execute(
            """UPDATE pages SET removed_at = now() WHERE kind = 'html' AND removed_at IS NULL AND NOT (url = ANY(%s))""",
            (urls,)).rowcount
        conn.execute("UPDATE crawl_runs SET finished_at = now(), status = 'succeeded', urls_removed = %s WHERE id = %s",
                     (removed, run_id))
    return {"new": len(set(urls) - before), "already_known": len(set(urls) & before), "removed": removed, "run_id": run_id}


def report(pages: list[dict]) -> None:
    print(f"\nUnique URLs: {len(pages)}")
    scopes = Counter(p["scope"] for p in pages)
    print("By scope:   " + ", ".join(f"{s} {scopes[s]}" for s in ("include", "low", "exclude")) +
          "   (Dec 6 analysis: include 948, low 2,310, exclude 140)")
    print("By reason:")
    for (scope, reason), n in Counter((p["scope"], p["reason"]) for p in pages).most_common():
        print(f"  {scope:<8} {n:>5}  {reason}")
    print("Included pages by section (top 15):")
    for sec, n in Counter(p["section"] for p in pages if p["scope"] == "include").most_common(15):
        print(f"  {n:>5}  /{sec}")
    print("Included pages by content type:  " +
          ", ".join(f"{t} {n}" for t, n in Counter(p["content_type"] for p in pages if p["scope"] == "include").most_common()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-dir", type=Path, help="folder with saved sitemap .xml files")
    ap.add_argument("--dry-run", action="store_true", help="report only; don't write to the database")
    args = ap.parse_args(argv)
    settings = load_settings()
    print("Reading sitemaps...")
    rows = read_dir(args.from_dir) if args.from_dir else fetch_live(settings)
    if not rows:
        sys.exit("No URLs found - check the sitemap source.")
    pages = classify(rows)
    report(pages)
    if args.dry_run:
        print("\nDry run - nothing written.")
        return
    res = save(settings, pages)
    print(f"\nSaved to the database (crawl run {res['run_id']}): {res['new']} new, {res['already_known']} already known, "
          f"{res['removed']} marked removed.")


if __name__ == "__main__":
    main()