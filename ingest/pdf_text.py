"""Text from a PDF: the text layer when there is one, OCR when the page is a scanned image."""

import io
import re

MIN_WORDS_PER_PAGE = 30          # below this on average, the PDF is treated as scanned (Dec 6 rule)


def text_layer(pdf: bytes) -> list[str]:
    import logging

    from pypdf import PdfReader
    logging.getLogger("pypdf").setLevel(logging.ERROR)        # broken PDFs spam warnings
    reader = PdfReader(io.BytesIO(pdf))
    return [(p.extract_text() or "") for p in reader.pages]


def looks_scanned(pages: list[str]) -> bool:
    words = sum(len(p.split()) for p in pages)
    return not pages or words / len(pages) < MIN_WORDS_PER_PAGE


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
    if looks_scanned(pages):
        if ocr is None:
            method = "scanned, no OCR"
        else:
            pages, method = ocr.pdf_to_text(pdf), "ocr"
    md = to_markdown(title, pages)
    return md, {"pages": len(pages), "method": method, "words": len(md.split())}