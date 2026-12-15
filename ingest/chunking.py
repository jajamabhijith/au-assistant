"""
Structure-aware chunking (Fix 2) and context headers (Fix 3).

- split at Markdown headings; small pages stay whole
- tables are never cut mid-row: small ones whole, big ones split by rows with the header repeated,
  and the line just above a table (often its date, e.g. 'w.e.f. 1st Sep 2026') travels with it
- neighbouring small text pieces of the same page are merged; button text ('Apply now') dropped
- every chunk gets a header: page, path, section, type, effective date, checked date
"""

import re
from dataclasses import dataclass, field
from datetime import date

from core.common.classify import content_type
from core.common.dates import effective_date
from core.common.text import clean_spaces

TEXT_MAX = 1500        # characters per text chunk (cut only between paragraphs)
TABLE_MAX = 4000       # characters per table chunk (~1,000 tokens)
SMALL_PAGE = 2000      # whole page = one chunk if shorter than this (and it has no table)

JUNK = re.compile(r"^(apply now|know more|read more|learn more|click here|view more|download|"
                  r"check eligibility|open (an )?account|get started|explore|\*|-)\W*$", re.I)
SITE_SUFFIX = re.compile(r"\s*\|\s*AU Small Finance Bank\s*$", re.I)


@dataclass
class Chunk:
    url: str
    title: str
    heading: str
    kind: str                       # page | text | table
    text: str
    content_type: str = "product"
    breadcrumb: str = ""
    effective_date: date | None = None
    checked_date: date | None = None
    table_part: str = ""
    header: str = ""
    extra: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {k: getattr(self, k) for k in ("url", "title", "heading", "kind", "text", "content_type", "breadcrumb",
                                              "effective_date", "checked_date", "table_part", "header")}

    @property
    def embed_text(self) -> str:
        return self.header + "\n\n" + self.text


def sections(text):
    """Yield (heading_path, lines) for each part of the page, split at Markdown headings."""
    path, lines = [], []
    for line in text.splitlines():
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            if lines:
                yield list(path), lines
            level, title = len(m.group(1)), m.group(2).strip()
            path = [p for p in path if p[0] < level] + [(level, title)]
            lines = []
        else:
            lines.append(line)
    if lines:
        yield list(path), lines


def blocks(lines):
    """Split a section's lines into ('text', [lines]) and ('table', caption, [rows]) blocks."""
    out, para, i = [], [], 0
    while i < len(lines):
        if lines[i].startswith("|"):
            caption = ""
            while para and not para[-1].strip():
                para.pop()
            if para and len(para[-1]) < 300:          # the line above a table is its caption
                caption = para.pop().strip()
            if any(p.strip() for p in para):
                out.append(("text", para))
            para, rows = [], []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            out.append(("table", caption, rows))
            continue
        para.append(lines[i])
        i += 1
    if any(p.strip() for p in para):
        out.append(("text", para))
    return out


def pack_text(lines):
    paras = [p.strip() for p in "\n".join(lines).split("\n\n") if p.strip()]
    chunks, cur = [], ""
    for p in paras:
        if cur and len(cur) + len(p) + 2 > TEXT_MAX:
            chunks.append(cur)
            cur = ""
        while len(p) > TEXT_MAX:                     # a single huge paragraph: cut at a sentence end
            cut = p.rfind(". ", 0, TEXT_MAX)
            cut = cut + 1 if cut > TEXT_MAX // 2 else TEXT_MAX
            chunks.append((cur + "\n\n" if cur else "") + p[:cut].strip())
            cur, p = "", p[cut:].strip()
        cur = (cur + "\n\n" + p) if cur else p
    if cur:
        chunks.append(cur)
    return chunks


def split_table(caption, rows):
    head = rows[:2] if len(rows) > 1 and re.fullmatch(r"\|[-| ]+\|", rows[1].strip()) else rows[:1]
    body = rows[len(head):]
    top = (caption + "\n") if caption else ""
    whole = top + "\n".join(rows)
    if len(whole) <= TABLE_MAX:
        return [whole]
    parts, cur = [], []
    base = size = len(top) + sum(len(h) + 1 for h in head)
    for r in body:
        if cur and size + len(r) + 1 > TABLE_MAX:
            parts.append(top + "\n".join(head + cur))
            cur, size = [], base
        cur.append(r)
        size += len(r) + 1
    if cur:
        parts.append(top + "\n".join(head + cur))
    return parts


def merge_small(chunks: list[Chunk]) -> list[Chunk]:
    """Merge neighbouring small text chunks of the same page (headings kept inline); drop button text."""
    out: list[Chunk] = []
    last_heading: dict[int, str] = {}
    for c in chunks:
        if c.kind == "text":
            c.text = "\n".join(line for line in c.text.splitlines() if not JUNK.match(line.strip())).strip()
            if len(c.text) < 15:
                continue
        prev = out[-1] if out else None
        if (prev and c.kind == "text" and prev.kind == "text" and prev.url == c.url
                and len(prev.text) + len(c.text) + len(c.heading) + 10 <= TEXT_MAX):
            label = c.heading.split(" > ")[-1] if c.heading != last_heading.get(id(prev)) else ""
            prev.text += ("\n\n### " + label + "\n" if label else "\n\n") + c.text
            last_heading[id(prev)] = c.heading
            continue
        if c.kind == "text" and c.heading:
            last_heading[id(c)] = c.heading
            c.text = "### " + c.heading.split(" > ")[-1] + "\n" + c.text
        out.append(c)
    return out


def build_header(c: Chunk) -> str:
    lines = [f"Page: {SITE_SUFFIX.sub('', c.title or '').strip()}"]
    if c.breadcrumb:
        lines.append(f"Path: {c.breadcrumb}")
    if c.heading:
        lines.append(f"Section: {c.heading}")
    meta = f"Type: {c.content_type}"
    if c.effective_date:
        meta += f" | Effective: {c.effective_date.isoformat()}"
    if c.checked_date:
        meta += f" | Checked: {c.checked_date.isoformat()}"
    lines.append(meta)
    return "\n".join(lines)


TEASER = re.compile(r"^(au\s+)?(blogs?|articles?)$|^(related|latest|recent|more|popular|top)\s+(au\s+)?"
                    r"(blogs?|articles?|posts?|reads?|stories)$|^(read|explore)\s+(our\s+)?(blogs?|articles?)$", re.I)


def is_teaser(heading: str) -> bool:
    """A 'related blogs' carousel on a product page ('Zenith+ Credit Card > AU Blogs > 4 Everyday Perks of the Laksya
    card'): it carries the product's name in its header but says nothing about the product (Dec 15)."""
    return any(TEASER.match(part.strip()) for part in (heading or "").split(" > "))


def strip_teasers(md: str) -> str:
    """Remove teaser sections (a heading like '## AU Blogs' and everything under it, up to the next heading of the
    same or a higher level)."""
    out, skip_level = [], 0
    for line in md.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            level = len(m.group(1))
            if skip_level and level <= skip_level:
                skip_level = 0
            if not skip_level and is_teaser(m.group(2)):
                skip_level = level
        if not skip_level:
            out.append(line)
    return "\n".join(out)


def chunk_page(url: str, title: str, text: str, breadcrumb: str = "", checked: date | None = None,
               ctype: str | None = None, effective: date | None = None) -> list[Chunk]:
    """One extracted page (Markdown) -> chunks with context headers.
    ctype: content type when already known (PDFs: from the PDF rules), else from the URL.
    effective: the document's effective date, used for chunks that don't state their own."""
    text = clean_spaces(text)
    ctype = ctype or content_type(url)
    if ctype not in ("blog", "campaign"):
        text = strip_teasers(text)
    base = {"url": url, "title": title, "breadcrumb": breadcrumb, "content_type": ctype, "checked_date": checked}
    raw: list[Chunk] = []
    if len(text) < SMALL_PAGE and not re.search(r"^\|", text, re.M):
        raw.append(Chunk(heading="", kind="page", text=text, **base))
    else:
        for path, lines in sections(text):
            heading = " > ".join(t for _, t in path)
            for b in blocks(lines):
                if b[0] == "text":
                    raw += [Chunk(heading=heading, kind="text", text=t, **base) for t in pack_text(b[1])]
                else:
                    parts = split_table(b[1], b[2])
                    raw += [Chunk(heading=heading, kind="table", text=t, table_part=f"{n}/{len(parts)}", **base)
                            for n, t in enumerate(parts, 1)]
    chunks = merge_small(raw)
    for c in chunks:
        c.effective_date = effective_date(c.heading + "\n" + c.text) or effective
        c.header = build_header(c)
    return chunks