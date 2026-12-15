"""Text from a PDF: the text layer when there is one, OCR when the page is a scanned image."""

import io
import re
import unicodedata

MIN_WORDS_PER_PAGE = 30          # below this on average, the PDF is treated as scanned (Dec 6 rule)
ODD = {"So", "Co", "Cn", "Cs"}     # other symbols (icons, ©), private use (icon fonts), unassigned, surrogates


def garbled(text: str) -> bool:
    """Text that extracted as broken glyphs ('स�दे') or icon-font characters (a PDF font without a proper character map).
    0.5%+ replacement marks '�', or 30%+ characters that never appear in real text. Letters of any script, Indian
    vowel signs, digits, punctuation, ₹ and maths signs all count as normal (Dec 15: vowel signs were miscounted)."""
    t = "".join(text.split())
    if not t:
        return True
    odd = sum(unicodedata.category(ch) in ODD for ch in t)
    return t.count("\ufffd") / len(t) > 0.005 or odd / len(t) > 0.3


def text_layer(pdf: bytes) -> list[str]:
    import logging

    from pypdf import PdfReader
    logging.getLogger("pypdf").setLevel(logging.ERROR)        # broken PDFs spam warnings
    reader = PdfReader(io.BytesIO(pdf))
    return [(p.extract_text() or "") for p in reader.pages]


def looks_scanned(pages: list[str]) -> bool:
    words = sum(len(p.split()) for p in pages)
    return not pages or words / len(pages) < MIN_WORDS_PER_PAGE


REPEAT_SHARE = 0.9   # a page whose lines already appeared earlier (90%+) is a repeat
REPEAT_MIN_LINES = 10


def drop_repeated_pages(pages: list[str]) -> list[str]:
    """Some PDFs give the WHOLE document as the text of every page (each page only shows part of one big text block):
    a 24-page agreement became 2.4 million characters. Pages whose lines (90%+) already appeared earlier are emptied;
    page numbers are kept. Normal PDFs repeat only a few header/footer lines, far below 90%."""
    seen: set[str] = set()
    out = []
    for text in pages:
        lines = {line.strip() for line in text.splitlines() if line.strip()}
        if len(lines) >= REPEAT_MIN_LINES and len(lines & seen) / len(lines) >= REPEAT_SHARE:
            out.append("")
            continue
        seen |= lines
        out.append(text)
    return out


def dedupe_markdown_pages(md: str) -> str:
    """The same for text already stored as '# Title / ## Page N' Markdown."""
    parts = re.split(r"(^## Page \d+[^\n]*\n)", md, flags=re.M)
    head, heads, bodies = parts[0], parts[1::2], parts[2::2]
    kept = drop_repeated_pages(bodies)
    return head + "".join(h + b for h, b in zip(heads, kept, strict=True) if b.strip())


def to_markdown(title: str, pages: list[str]) -> str:
    """One Markdown document: the title, then '## Page N' sections (chunking splits at these headings)."""
    parts = [f"# {title}"]
    for i, text in enumerate(pages, 1):
        text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")   # NUL: PostgreSQL refuses it
        text = re.sub(r"[ \t]+\n", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        if text:
            parts.append(f"## Page {i}\n\n{text}")
    return "\n\n".join(parts)


def pdf_to_markdown(pdf: bytes, title: str, ocr=None) -> tuple[str, dict]:
    """Returns (markdown, info). info: pages, method ('text' | 'ocr' | 'scanned, no OCR'), words."""
    pages = text_layer(pdf)
    method = "text"
    if looks_scanned(pages) or garbled("\n".join(pages)):       # scanned, or a text layer that reads as garbage
        if ocr is None:
            method = "scanned, no OCR"
        else:
            pages, method = ocr.pdf_to_text(pdf), "ocr"
    md = to_markdown(title, drop_repeated_pages(pages))
    return md, {"pages": len(pages), "method": method, "words": len(md.split())}