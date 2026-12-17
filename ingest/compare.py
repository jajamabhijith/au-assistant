"""
What a document says that a reference text doesn't: used to decide whether a PDF (e.g. a brochure) adds
anything beyond the HTML page that links to it. Also useful later for near-duplicate checks.
"""

import re

from core.common.text import tokens

NUM = re.compile(r"(?:rs\.?\s*|₹\s*)?\d[\d,]*(?:\.\d+)?\s*%?", re.I)
MIN_LINE_WORDS = 6        # shorter lines are headings / labels, not facts
NEW_IF_BELOW = 0.5        # a line is 'new' if under half of its words appear in the reference


GROUP_SPACE = re.compile(r"(?<=\d)[\u00a0\u202f\u2009\u2007](?=\d{2,3}\b)")   # '20 000' (thin space) -> '20000'


def numbers(text: str) -> set[str]:
    """'₹ 2,000', 'Rs.2000', '₹20 000' (thin space) -> '2000' / '20000';  '16 %' -> '16%'.
    Single digits without % are ignored (list items, pages)."""
    out = set()
    text = GROUP_SPACE.sub("", text or "")
    for m in NUM.finditer(text):
        n = re.sub(r"rs\.?|₹|[,\s]", "", m.group(0).lower())
        n = n.rstrip(".")
        if n and (len(n.rstrip("%")) > 1 or n.endswith("%")):
            out.add(n)
    return out


def fact_lines(text: str) -> list[str]:
    lines = []
    for raw in re.split(r"\n+|(?<=[.;:])\s+(?=[A-Z])", text):
        line = raw.strip(" -•*#|\t")
        if line.lower().startswith("page ") or len([t for t in tokens(line) if len(t) > 2]) < MIN_LINE_WORDS:
            continue
        lines.append(line)
    return lines


def as_reference(text: str) -> tuple[set[str], set[str]]:
    """Pre-computed (words, numbers) of a reference text - reuse it when comparing many documents to one page."""
    return set(tokens(text)), numbers(text)


def new_facts(doc: str, reference: str | tuple[set[str], set[str]]) -> dict:
    """{'numbers': new numbers, 'lines': new lines, 'lines_total': n} - what `doc` has that `reference` lacks."""
    ref_tokens, ref_numbers = as_reference(reference) if isinstance(reference, str) else reference
    new_lines, lines = [], fact_lines(doc)
    for line in lines:
        words = [t for t in tokens(line) if len(t) > 2]
        if sum(w in ref_tokens for w in words) / len(words) < NEW_IF_BELOW:
            new_lines.append(line)
    return {"numbers": sorted(numbers(doc) - ref_numbers), "lines": new_lines, "lines_total": len(lines)}


def verdict(facts: dict) -> str:
    n_num, n_lines = len(facts["numbers"]), len(facts["lines"])
    if n_num >= 5 or n_lines >= 5:
        return "adds a lot"
    if n_num or n_lines:
        return "adds a little"
    return "nothing new"


# Bump when HTML/PDF extraction changes in a way that changes stored text (titles, repeated pages, OCR rules ...).
# Stored with every page version, so the change report can say "re-extracted (parser updated)" (Dec 17).
EXTRACTOR_VERSION = "2026-12-17"


def raw_hash(data: bytes | str) -> str:
    import hashlib
    return hashlib.md5(data.encode("utf-8", "replace") if isinstance(data, str) else data).hexdigest()