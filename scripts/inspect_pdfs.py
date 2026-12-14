"""
Look inside one PDF type group before deciding to keep or skip it.

    python scripts/inspect_pdfs.py                 # the 'other' group (default)
    python scripts/inspect_pdfs.py "product brochure"
    python scripts/inspect_pdfs.py forms --sample 60
"""

import argparse
import random
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.config import load_settings  # noqa: E402
from core.db import connect  # noqa: E402
from ingest.pdf_types import pdf_type  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("group", nargs="?", default="other")
    ap.add_argument("--sample", type=int, default=40)
    args = ap.parse_args()
    with connect(load_settings()) as conn:
        urls = [u for (u,) in conn.execute("SELECT url FROM pages WHERE kind = 'pdf'")]
    group = [u for u in urls if pdf_type(u) == args.group]
    print(f"'{args.group}': {len(group)} of {len(urls)} PDF links\n")
    folders = Counter(unquote(u.rsplit("/", 1)[0]).replace("https://www.au.bank.in", "") for u in group)
    parents = Counter()
    for folder, n in folders.items():
        parts = [p for p in folder.split("/") if p]
        parents["/" + "/".join(parts[:2]) if parts else "/"] += n
    print(f"All of them, by parent folder ({len(folders)} folders in {len(parents)} parents; counts add up to {len(group)}):")
    for parent, n in parents.most_common():
        subs = [f for f in folders if f == parent or f.startswith(parent + "/")]
        print(f"  {n:>4}  {parent}" + (f"   ({len(subs)} sub-folders)" if len(subs) > 1 else ""))
    random.seed(1)
    print(f"\n{min(args.sample, len(group))} random file names:")
    for u in sorted(random.sample(group, min(args.sample, len(group)))):
        print("  " + unquote(u.rsplit("/", 1)[1]))


if __name__ == "__main__":
    main()