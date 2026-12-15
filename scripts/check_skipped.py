"""
Check two skipped PDF groups before deciding they really are useless.

    python scripts/check_skipped.py brochures              # 15 random brochures vs the page that links each one
    python scripts/check_skipped.py brochures --sample 25
    python scripts/check_skipped.py other                  # every 'other' PDF, grouped by folder, with its linking page

brochures: downloads the sample (nothing is written to the database), extracts text (OCR if scanned), finds the
           HTML page that links to it, and reports what the brochure says that the page doesn't. Brochure text is
           saved to data/check/brochures/ so you can open and read it.
other:     lists all of them and writes data/check/other_pdfs.csv (open it in Excel / VS Code).
Anything worth keeping -> a general rule in ingest/pdf_types.py (no hand-picked lists).
"""

import argparse
import csv
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.config import ROOT, load_settings  # noqa: E402
from core.db import connect  # noqa: E402
from core.common.text import word_set  # noqa: E402
from ingest.compare import new_facts, verdict  # noqa: E402
from ingest.pdf_types import file_stem, pdf_type  # noqa: E402

OUT = ROOT / "data" / "check"
HREF = re.compile(r"""href\s*=\s*["']([^"']+?\.pdf[^"']*)["']""", re.I)
SITE = "https://www.au.bank.in"


def key(url: str) -> str:
    return unquote(urlparse(url).path).lower().replace(" ", "%20")


def linking_pages(conn, wanted: list[str]) -> dict[str, list[tuple[str, int]]]:
    """For each wanted PDF url: [(page url, page words)] of the HTML pages whose saved HTML links to it."""
    want = {key(u): u for u in wanted}
    rows = conn.execute("""SELECT DISTINCT ON (p.id) p.url, v.raw_path, length(v.text_md) - length(replace(v.text_md, ' ', ''))
                           FROM pages p JOIN page_versions v ON v.page_id = p.id
                           WHERE p.kind = 'html' AND p.removed_at IS NULL AND v.raw_path <> ''
                           ORDER BY p.id, v.fetched_at DESC, v.id DESC""").fetchall()
    found: dict[str, list[tuple[str, int]]] = defaultdict(list)
    print(f"Looking for links in {len(rows)} saved pages ...", flush=True)
    for page_url, raw_path, words in rows:
        path = Path(raw_path)
        if not path.exists():
            continue
        html = path.read_text(encoding="utf-8", errors="ignore")
        for href in set(HREF.findall(html)):
            k = key(urljoin(page_url, href.strip()))
            if k in want:
                found[want[k]].append((page_url, words))
    return found


def best_page(pdf_url: str, pages: list[tuple[str, int]]) -> tuple[str, int] | None:
    """The linking page whose URL shares most words with the PDF's file name (the product page, not a hub)."""
    if not pages:
        return None
    stem = word_set(file_stem(pdf_url))
    return max(pages, key=lambda p: (len(stem & word_set(urlparse(p[0]).path)), len(urlparse(p[0]).path)))


def page_text(conn, url: str) -> str:
    row = conn.execute("""SELECT v.text_md FROM page_versions v JOIN pages p ON p.id = v.page_id WHERE p.url = %s
                          ORDER BY v.fetched_at DESC, v.id DESC LIMIT 1""", (url,)).fetchone()
    return row[0] if row else ""


def short(url: str) -> str:
    return url.replace(SITE, "") or "/"


def check_brochures(conn, settings, sample: int) -> None:
    from core.providers import make_ocr
    from ingest.fetcher import Fetcher
    from ingest.pdf_text import pdf_to_markdown
    from ingest.pdfs import safe_url

    group = sorted(u for (u,) in conn.execute("SELECT url FROM pages WHERE kind = 'pdf' AND removed_at IS NULL")
                   if pdf_type(u) == "product brochure")
    random.seed(1)
    picked = random.sample(group, min(sample, len(group)))
    links = linking_pages(conn, picked)
    try:
        ocr = make_ocr(settings)
    except Exception as e:
        ocr = None
        print(f"OCR not available ({e})")
    fetcher = Fetcher(settings.user_agent, settings.crawl_delay_s)
    (OUT / "brochures").mkdir(parents=True, exist_ok=True)
    verdicts = Counter()
    print(f"\nBrochures: checking {len(picked)} of {len(group)}\n")
    for n, url in enumerate(picked, 1):
        name = unquote(url.rsplit("/", 1)[1])
        res = fetcher.get(safe_url(url))
        if not res.ok or not res.body.startswith(b"%PDF"):
            print(f"{n:>2}. {name}\n    could not download ({res.error or 'HTTP ' + str(res.status)})\n")
            verdicts["download failed"] += 1
            continue
        md, info = pdf_to_markdown(res.body, name, ocr)
        (OUT / "brochures" / (file_stem(url)[:80] + ".md")).write_text(md, encoding="utf-8")
        page = best_page(url, links.get(url, []))
        facts = new_facts(md, page_text(conn, page[0]) if page else "")
        v = verdict(facts) if page else "no page links it"
        verdicts[v] += 1
        print(f"{n:>2}. {name}  ({info['method']}, {info['pages']} pages, {info['words']} words)")
        if page:
            others = len(links[url]) - 1
            print(f"    page: {short(page[0])}  ({page[1]} words)" + (f"  + linked from {others} more" if others else ""))
        else:
            print("    page: none of the saved pages links to it")
        nums = facts["numbers"]
        print(f"    new numbers: {len(nums)}" + (f"  ({', '.join(nums[:8])}{' ...' if len(nums) > 8 else ''})" if nums else ""))
        print(f"    new lines:   {len(facts['lines'])} of {facts['lines_total']}")
        for line in facts["lines"][:3]:
            print(f"      e.g. {line[:110]}")
        print(f"    -> {v}\n")
    fetcher.close()
    print("Summary: " + ", ".join(f"{k} {v}" for k, v in verdicts.most_common()))
    print(f"Brochure texts saved in {OUT / 'brochures'}")


def check_other(conn) -> None:
    group = sorted(u for (u,) in conn.execute("SELECT url FROM pages WHERE kind = 'pdf' AND removed_at IS NULL")
                   if pdf_type(u) == "other")
    links = linking_pages(conn, group)
    by_folder: dict[str, list[str]] = defaultdict(list)
    for u in group:
        by_folder[unquote(u.rsplit("/", 1)[0]).replace(SITE, "") or "/"].append(u)
    OUT.mkdir(parents=True, exist_ok=True)
    csv_path = OUT / "other_pdfs.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["folder", "file", "linked_from", "url"])
        print(f"\n'other': {len(group)} PDFs in {len(by_folder)} folders\n")
        for folder in sorted(by_folder, key=lambda k: (-len(by_folder[k]), k)):
            print(f"{folder}   ({len(by_folder[folder])})")
            for u in by_folder[folder]:
                page = best_page(u, links.get(u, []))
                name = unquote(u.rsplit("/", 1)[1])
                print(f"    {name:<60}  <- {short(page[0]) if page else '(no saved page links it)'}")
                w.writerow([folder, name, short(page[0]) if page else "", u])
            print()
    print(f"Also saved as {csv_path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("group", choices=["brochures", "other"])
    ap.add_argument("--sample", type=int, default=15)
    args = ap.parse_args()
    settings = load_settings()
    with connect(settings) as conn:
        if args.group == "brochures":
            check_brochures(conn, settings, args.sample)
        else:
            check_other(conn)


if __name__ == "__main__":
    main()