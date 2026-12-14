"""
Why is a document's stored text so big? Size per page, whitespace, repeated lines, longest lines.

    python scripts/inspect_text.py commercial_card_member_agreement
    python scripts/inspect_text.py brokerage-structure
(the argument is any part of the URL; the first match is shown)
"""

import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.config import load_settings  # noqa: E402
from core.db import connect  # noqa: E402


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    with connect(load_settings()) as conn:
        row = conn.execute("""SELECT p.url, v.text_md FROM pages p JOIN page_versions v ON v.page_id = p.id
                              WHERE p.url ILIKE %s ORDER BY v.fetched_at DESC LIMIT 1""", (f"%{sys.argv[1]}%",)).fetchone()
    if not row:
        sys.exit("No stored text for a URL containing that.")
    url, text = row
    print(url)
    compact = len(re.sub(r"\s", "", text))
    print(f"characters: {len(text):,}   without whitespace: {compact:,}   lines: {text.count(chr(10)) + 1:,}")
    pages = re.split(r"^## Page \d+", text, flags=re.M)[1:]
    print("characters per PDF page: " + ", ".join(f"{len(p):,}" for p in pages[:40]))
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    print("\nmost repeated lines:")
    for line, n in Counter(lines).most_common(8):
        print(f"  {n:>6} x  {line[:100]!r}")
    print("\nlongest lines:")
    for line in sorted(lines, key=len, reverse=True)[:3]:
        print(f"  {len(line):,} chars: {line[:150]!r} ...")
    runs = re.findall(r"(\S)\1{20,}", text)
    if runs:
        print(f"\nruns of one repeated character (20+): {len(runs)}, e.g. {Counter(runs).most_common(5)}")


if __name__ == "__main__":
    main()