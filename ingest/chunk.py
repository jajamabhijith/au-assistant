"""
Day 2, step 5 - chunking: every indexable document -> chunks with context headers, saved into a NEW index version
(status 'building'; embeddings are step 6, activation step 7). The active index is never touched.

    python -m ingest.chunk              # build a new index version
    python -m ingest.chunk --dry-run    # chunk and report, save nothing

What goes in:
  web pages  (include + low, not removed, not a duplicate)  -> prototype v1.1 chunking (headings, 1,500-char text,
                                                                tables by rows with header repeated, context header)
  PDFs       (kept, not a duplicate)                          -> same, page by page; title from the PDF rules;
                                                                'Path: PDF linked from <page>'; notices get
                                                                'Also available in: Hindi, Tamil ...'
  forms      (catalogue)                                      -> ONE chunk per form: title, category, languages and
                                                                a download link per language
  repeated chunks: a chunk whose text already appeared (near-identical documents, boilerplate) is indexed once
  garbled chunks:  text that extracted as broken glyphs or mostly symbols is not indexed
Unfinished versions from earlier runs (status 'building') are deleted first.
"""

import argparse
import hashlib
import re
import statistics
import time
from collections import Counter, defaultdict
from urllib.parse import unquote, urlparse

from core.config import load_settings
from ingest.chunking import SITE_SUFFIX, Chunk, build_header, chunk_page
from ingest.pdf_text import dedupe_markdown_pages, garbled
from ingest.pdf_types import group_variants, language_of, pdf_type

BIG_DOC = 150        # chunks; flagged in the report for a look
GARBLED_BY_DOC: Counter = Counter()   # filled by chunk_documents, printed by report
NOTICE = re.compile(r"/notice-board-language/([^/]+)/[^/]+$", re.I)


def pdf_markdown(title: str, text: str) -> str:
    """Stored PDF text starts with the title used at download time ('# English (PDF)'); use the current title."""
    body = re.sub(r"\A# [^\n]*\n+", "", text or "")
    return dedupe_markdown_pages(f"# {title}\n\n{body}")


def notice_languages(urls: list[str]) -> dict[str, list[str]]:
    """{notice topic folder: other languages} from all notice PDF links, e.g. {'rtgs-neft-timings': ['Hindi', ...]}."""
    out: dict[str, set[str]] = defaultdict(set)
    for u in urls:
        m = NOTICE.search(unquote(urlparse(u).path))
        if m and language_of(u) != "English":
            out[m.group(1).lower()].add(language_of(u))
    return {k: sorted(v) for k, v in out.items()}


def notice_topic(url: str) -> str | None:
    m = NOTICE.search(unquote(urlparse(url).path))
    return m.group(1).lower() if m else None


def form_chunks(forms: list[tuple[int, str]]) -> list[tuple[int, Chunk]]:
    """Catalogue PDFs [(page_id, url)] -> one chunk per form / language-only document (all its languages together)."""
    ids = {u: pid for pid, u in forms}
    out = []
    for (category, title), by_lang in sorted(group_variants([u for _, u in forms]).items()):
        langs = sorted(by_lang, key=lambda lang: (lang != "English", lang))
        main = by_lang[langs[0]]
        is_form = pdf_type(main) == "forms"
        label = "Form" if is_form else "Document"
        lines = [f"{label}: {title}", f"Category: {category}", f"Available in: {', '.join(langs)}"]
        lines += [f"Download ({lang}): {by_lang[lang]}" for lang in langs]
        c = Chunk(url=main, title=f"{title} ({label.lower()})", heading="", kind="form" if is_form else "document",
                  text="\n".join(lines), content_type="support",
                  breadcrumb=f"Forms > {category}" if is_form else f"Documents > {category}")
        c.header = build_header(c)
        out.append((ids[main], c))
    return out


def drop_garbled(chunks: list[tuple[int, Chunk]]) -> tuple[list[tuple[int, Chunk]], Counter]:
    """-> (kept chunks, {url: number of garbled chunks dropped}) - the report lists them so nothing is lost unseen."""
    kept, dropped = [], Counter()
    for pid, c in chunks:
        if garbled(c.text):
            dropped[c.url] += 1
        else:
            kept.append((pid, c))
    return kept, dropped


def section_of(heading: str) -> str:
    """The heading without its first part (the page title): 'Green FD > 2) For Senior Citizen' -> '2) For Senior Citizen'."""
    parts = [p.strip() for p in (heading or "").split(" > ")]
    return " > ".join(parts[1:]).lower()


def drop_repeated_chunks(chunks: list[tuple[int, Chunk]]) -> tuple[list[tuple[int, Chunk]], int]:
    """A chunk whose text AND section (ignoring spacing and case) already appeared is dropped: near-identical
    documents (two copies of the same T&C) and boilerplate repeated on many pages are indexed once.
    The section counts because the same rows under another heading mean another product (Dec 15: the regular
    senior citizen FD table has the same rates as the Green FD one and was dropped as a 'repeat').
    Documents come in preferred order (web page before PDF, include before low, shorter URL), so the best copy wins."""
    seen: set[str] = set()
    out, dropped = [], 0
    for pid, c in chunks:
        norm = re.sub(r"\s+", " ", c.text).strip().lower()
        key = hashlib.sha256((section_of(c.heading) + "\n" + norm).encode("utf-8")).hexdigest()
        if key in seen:
            dropped += 1
            continue
        seen.add(key)
        out.append((pid, c))
    return out, dropped


def text_hash(c: Chunk) -> str:
    return hashlib.sha256(c.embed_text.encode("utf-8")).hexdigest()


def load_documents(conn) -> list[dict]:
    cols = ["id", "url", "kind", "title", "breadcrumb", "content_type", "effective_date", "checked", "text"]
    rows = conn.execute("""
        SELECT p.id, p.url, p.kind, p.title, p.breadcrumb, p.content_type, p.effective_date, p.last_success::date,
               (SELECT v.text_md FROM page_versions v WHERE v.page_id = p.id ORDER BY v.fetched_at DESC, v.id DESC LIMIT 1)
        FROM pages p
        WHERE p.removed_at IS NULL AND p.canonical_url IS NULL AND p.content_hash IS NOT NULL
          AND ((p.kind = 'html' AND p.scope IN ('include', 'low')) OR (p.kind = 'pdf' AND p.scope = 'include'))
        ORDER BY p.kind, (p.scope <> 'include'), length(p.url), p.url""").fetchall()   # preferred copies first
    return [dict(zip(cols, r, strict=True)) for r in rows]


def linked_from(conn) -> dict[str, str]:
    """{pdf url: title of a customer page that links it} - gives PDF chunks a 'Path' (e.g. the card's name)."""
    out: dict[str, str] = {}
    for pdf, title in conn.execute("""
            SELECT l.pdf_url, p.title FROM pdf_links l JOIN pages p ON p.url = l.page_url
            WHERE p.removed_at IS NULL AND p.title IS NOT NULL ORDER BY (p.scope <> 'include'), length(p.url)"""):
        out.setdefault(pdf, SITE_SUFFIX.sub("", title).strip())
    return out


def chunk_documents(conn) -> tuple[list[tuple[int, Chunk]], Counter]:
    docs = load_documents(conn)
    sources = linked_from(conn)
    all_pdfs = [u for (u,) in conn.execute("SELECT url FROM pages WHERE kind = 'pdf'")]
    languages = notice_languages(all_pdfs)
    out: list[tuple[int, Chunk]] = []
    stats = Counter()
    for d in docs:
        if d["kind"] == "html":
            chunks = chunk_page(d["url"], d["title"] or "", d["text"] or "", d["breadcrumb"] or "", d["checked"])
        else:
            text = pdf_markdown(d["title"] or "PDF", d["text"])
            topic = notice_topic(d["url"])
            if topic and languages.get(topic):
                text += "\n\nAlso available in: " + ", ".join(languages[topic])
            path = f"PDF linked from: {sources[d['url']]}" if d["url"] in sources else "PDF"
            chunks = chunk_page(d["url"], d["title"] or "PDF", text, path, d["checked"],
                                ctype=d["content_type"], effective=d["effective_date"])
        stats[f"{d['kind']} documents"] += 1
        if not chunks:
            stats[f"{d['kind']} documents with no chunk"] += 1
        out += [(d["id"], c) for c in chunks]
    forms = conn.execute("""SELECT id, url FROM pages WHERE kind = 'pdf' AND scope = 'catalogue'
                            AND removed_at IS NULL AND canonical_url IS NULL""").fetchall()
    out, stats["repeated chunks dropped"] = drop_repeated_chunks(out)
    out, garbled_by_doc = drop_garbled(out)
    stats["garbled chunks dropped"] = sum(garbled_by_doc.values())
    GARBLED_BY_DOC.clear()
    GARBLED_BY_DOC.update(garbled_by_doc)
    stats["form files"] = len(forms)
    out += form_chunks(forms)
    return out, stats


def report(chunks: list[tuple[int, Chunk]], stats: Counter) -> None:
    print("Documents: " + ", ".join(f"{k} {v}" for k, v in stats.items()))
    by_kind = Counter(c.kind for _, c in chunks)
    by_type = Counter(c.content_type for _, c in chunks)
    sizes = [len(c.text) for _, c in chunks]
    print(f"Chunks: {len(chunks)}  ->  " + ", ".join(f"{k} {v}" for k, v in by_kind.most_common()))
    print("  by content type: " + ", ".join(f"{k} {v}" for k, v in by_type.most_common()))
    if sizes:
        print(f"  size (characters): median {int(statistics.median(sizes))}, max {max(sizes)}, "
              f"under 100: {sum(s < 100 for s in sizes)}")
    per_doc = Counter(c.url for _, c in chunks)
    print("  most chunks per document: " + ", ".join(
        f"{u.replace('https://www.au.bank.in', '')[:60]} ({n})" for u, n in per_doc.most_common(5)))
    if GARBLED_BY_DOC:
        print(f"  garbled chunks dropped, by document ({len(GARBLED_BY_DOC)} documents; kept chunks of the same document "
              "in brackets):")
        for u, n in GARBLED_BY_DOC.most_common(15):
            print(f"    {n:>4} dropped ({per_doc.get(u, 0)} kept)  {u.replace('https://www.au.bank.in', '')}")
    big = [(u, n) for u, n in per_doc.items() if n > BIG_DOC]
    if big:
        print(f"  CHECK: {len(big)} documents have over {BIG_DOC} chunks (a whole register or list, not an answer source?):")
        for u, n in sorted(big, key=lambda x: -x[1]):
            print(f"    {n:>5}  {u}")


def save(conn, settings, chunks: list[tuple[int, Chunk]], stats: Counter) -> int:
    old = conn.execute("DELETE FROM index_versions WHERE status = 'building' RETURNING id").fetchall()
    if old:
        print(f"Deleted unfinished index versions: {', '.join(str(r[0]) for r in old)}")
    vid = conn.execute("INSERT INTO index_versions (embed_model, embed_dim, status, notes) VALUES (%s, %s, 'building', %s) "
                       "RETURNING id", (settings.embed_model, settings.embed_dim,
                                        "; ".join(f"{k} {v}" for k, v in stats.items()))).fetchone()[0]
    with conn.cursor() as cur:
        cur.executemany(
            """INSERT INTO chunks (index_version, page_id, url, title, heading, kind, content_type, effective_date,
                                   checked_date, header, text, text_hash) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            [(vid, pid, c.url, c.title, c.heading, c.kind, c.content_type, c.effective_date, c.checked_date, c.header,
              c.text, text_hash(c)) for pid, c in chunks])
    conn.execute("UPDATE index_versions SET chunks = %s WHERE id = %s", (len(chunks), vid))
    conn.commit()
    return vid


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    settings = load_settings()
    from core.db import apply_schema, connect
    t0 = time.monotonic()
    with connect(settings) as conn:
        apply_schema(conn)
        chunks, stats = chunk_documents(conn)
        report(chunks, stats)
        if args.dry_run:
            print("\n(dry run - nothing saved)")
            return
        vid = save(conn, settings, chunks, stats)
    print(f"\nSaved {len(chunks)} chunks as index version {vid} (status 'building', no embeddings yet) "
          f"in {time.monotonic() - t0:.0f}s. Next: python -m ingest.embed")


if __name__ == "__main__":
    main()