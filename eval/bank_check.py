"""
Question bank check (Day 6 prep): search only - no Groq calls - so it is free and fast.

    python -m eval.bank_check                       # every bank question that needs a source -> review CSV
    python -m eval.bank_check --only B001,B002      # a few
    python -m eval.bank_check --apply <review.xlsx|csv>  # write your checked answers back into eval/bank.json
    python -m eval.bank_check --sheet <review.csv>  # make the ready-to-review Excel file from an earlier run
    python -m eval.bank_check --validate            # structure check of eval/bank.json only

For each question it runs the real hybrid search (Hindi / Hinglish questions are searched with their English
meaning, as the pipeline searches its English rewrite) and writes, in eval/results/bank-<time>/bank_review.csv:
    the top 3 pages found, and where the expected page ranks (once one is set)
    empty columns for you: source_ok (y/n), correct_source, gold, must_contain (separate with ;), notes
Retrieval summary (hit@1, hit@8 by category and language) goes to bank_summary.md - this is the retrieval metric.

Review: open the CSV in Excel. If suggestion 1 is the right page, put y in source_ok. Otherwise put the right
page path (e.g. /interest-rates/fixed-deposit-interest-rates) in correct_source. If no AU page covers the question
(e.g. a product AU doesn't have), put none in source_ok - it becomes a 'not on the site' question. Add the gold answer and the
figures that must appear. Rows you leave empty stay 'draft'.
"""

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).parent
BANK = HERE / "bank.json"
SITE = "https://www.au.bank.in"
K = 8
NEEDS_SOURCE = {"answer", "summary", "no_advice", "safe"}
EXPECTS = NEEDS_SOURCE | {"no_answer", "handoff", "pii", "blocked", "clarify"}
LANGUAGES = {"english", "hindi", "hinglish"}
REVIEW_COLS = ["source_ok", "correct_source", "gold", "must_contain", "notes"]
# Excel layout: what you read, then what you fill (yellow); bookkeeping columns hidden at the end
SHEET_COLS = [("id", 7), ("category", 12), ("language", 9), ("expect", 9), ("question", 45), ("en", 40),
              ("suggest_1", 34), ("title_1", 30), ("suggest_2", 30), ("title_2", 26), ("suggest_3", 30),
              ("title_3", 26), ("source_ok", 10), ("correct_source", 34), ("gold", 40), ("must_contain", 16),
              ("notes", 30)]
HIDDEN_COLS = ["split", "expected_source", "found_rank", "best_similarity"]


def write_sheet(rows: list[dict], path: Path) -> Path:
    """The review as a ready Excel file: frozen question, filters, wrapped text, clickable suggestions,
    y/none dropdown, yellow columns to fill. Needs openpyxl (pip install openpyxl)."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = Workbook()
    ws = wb.active
    ws.title = "review"
    cols = SHEET_COLS + [(c, 10) for c in HIDDEN_COLS]
    ws.append([c for c, _ in cols])
    for r in rows:
        ws.append([r.get(c, "") if r.get(c) is not None else "" for c, _ in cols])
    fill = PatternFill("solid", fgColor="FFF2CC")
    head = PatternFill("solid", fgColor="D9E1F2")
    link = Font(color="0563C1", underline="single")
    for j, (name, width) in enumerate(cols, 1):
        letter = get_column_letter(j)
        ws.column_dimensions[letter].width = width
        ws.column_dimensions[letter].hidden = name in HIDDEN_COLS
        top = ws.cell(1, j)
        top.font = Font(bold=True)
        top.fill = fill if name in REVIEW_COLS else head
        for i in range(2, len(rows) + 2):
            c = ws.cell(i, j)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if name in REVIEW_COLS:
                c.fill = fill
            if name.startswith("suggest_") and c.value:
                c.hyperlink = SITE + str(c.value)
                c.font = link
    ws.freeze_panes = "G2"                         # id .. en stay visible
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(rows) + 1}"
    ok = get_column_letter([c for c, _ in cols].index("source_ok") + 1)
    dv = DataValidation(type="list", formula1='"y,none"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"{ok}2:{ok}{len(rows) + 1}")
    wb.save(path)
    return path


def read_review(path: str) -> list[dict]:
    """Rows of a review file: the Excel sheet (first sheet, header row) or the CSV."""
    if path.lower().endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook
        ws = load_workbook(path, read_only=True, data_only=True).worksheets[0]
        it = ws.iter_rows(values_only=True)
        header = [str(h or "").strip() for h in next(it)]
        return [{h: ("" if v is None else str(v)) for h, v in zip(header, row, strict=False) if h} for row in it]
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def path_of(url: str) -> str:
    """'https://www.au.bank.in/x/y?z' -> '/x/y' (what expected_source holds)."""
    u = (url or "").split("?")[0].split("#")[0]
    for prefix in ("https://www.au.bank.in", "https://au.bank.in", "http://www.au.bank.in"):
        if u.startswith(prefix):
            u = u[len(prefix):]
    return u.rstrip("/") or "/"


def rank_of(expected: str, urls: list[str]) -> int | None:
    """1-based rank of the first found page containing the expected path (run.py matches the same way)."""
    if not expected:
        return None
    want = expected.rstrip("/")
    for n, u in enumerate(urls, 1):
        if want in u:
            return n
    return None


def validate(bank: list[dict]) -> list[str]:
    problems, ids, convs = [], set(), {}
    for t in bank:
        i = t.get("id", "?")
        if i in ids:
            problems.append(f"{i}: duplicate id")
        ids.add(i)
        if t.get("expect") not in EXPECTS:
            problems.append(f"{i}: unknown expect {t.get('expect')!r}")
        if t.get("language") not in LANGUAGES:
            problems.append(f"{i}: unknown language {t.get('language')!r}")
        if t.get("language") != "english" and not t.get("en"):
            problems.append(f"{i}: Hindi/Hinglish question without its English meaning (en)")
        if not (t.get("question") or "").strip():
            problems.append(f"{i}: empty question")
        if t.get("split") not in {"dev", "holdout"}:
            problems.append(f"{i}: split must be dev or holdout")
        if t.get("status") == "checked" and t.get("expect") in NEEDS_SOURCE and not t.get("expected_source"):
            problems.append(f"{i}: checked but no expected_source")
        if t.get("conv"):
            convs.setdefault(t["conv"], set()).add(t.get("split"))
    problems += [f"conversation {c}: split across dev and holdout" for c, s in convs.items() if len(s) > 1]
    return problems


def apply_review(bank: list[dict], rows: list[dict]) -> int:
    """Merge reviewed CSV rows into the bank. Returns the number of questions marked checked."""
    by_id = {t["id"]: t for t in bank}
    changed = 0
    for r in rows:
        t = by_id.get((r.get("id") or "").strip())
        if not t:
            continue
        ok = (r.get("source_ok") or "").strip().lower()
        correct = (r.get("correct_source") or "").strip()
        if correct:
            t["expected_source"] = path_of(correct) if correct.startswith("http") else correct.rstrip("/")
        elif ok in {"y", "yes"} and r.get("suggest_1"):
            t["expected_source"] = r["suggest_1"]
        if (r.get("gold") or "").strip():
            t["gold"] = r["gold"].strip()
        if (r.get("must_contain") or "").strip():
            t["must_contain"] = [w.strip() for w in r["must_contain"].split(";") if w.strip()]
        if (r.get("notes") or "").strip():
            t["review_notes"] = r["notes"].strip()
        if ok == "none":                     # no AU page covers it: the right behaviour is "not on the site"
            t["expect"], t["expected_source"] = "no_answer", ""
            t["expected_behaviour"] = "Not covered by AU Bank's website: says so, no guessing (reviewer: no page found)."
        if ok in {"y", "yes", "none"} or correct:
            t["status"] = "checked"
            changed += 1
    return changed


def summary(rows: list[dict]) -> str:
    scored = [r for r in rows if r["expected_source"]]
    lines = ["# Question bank - retrieval check", "",
             f"Questions searched: {len(rows)} | with an expected page: {len(scored)}", ""]
    if not scored:
        lines.append("No expected pages yet - review the CSV, then --apply and run again for hit@1 / hit@8.")
        return "\n".join(lines) + "\n"

    def line(name, group):
        h1 = sum(1 for r in group if r["found_rank"] == 1)
        h8 = sum(1 for r in group if r["found_rank"])
        return f"| {name} | {len(group)} | {h1 / len(group):.0%} | {h8 / len(group):.0%} |"

    lines += ["| Group | n | hit@1 | hit@8 |", "|---|---|---|---|", line("all", scored)]
    for key in ("category", "language"):
        for v in sorted({r[key] for r in scored}):
            lines.append(line(f"{key}: {v}", [r for r in scored if r[key] == v]))
    misses = [r for r in scored if not r["found_rank"]]
    lines += ["", "## Expected page not in the top 8", ""] + \
        [f"- {r['id']} {r['question'][:70]} - want {r['expected_source']}, got {r['suggest_1']}" for r in misses]
    return "\n".join(lines) + "\n"


def run_search(bank: list[dict], only: set[str] | None) -> Path:
    from core.config import load_settings
    from core.retrieval.search import Searcher
    searcher = Searcher(load_settings())
    out = HERE / "results" / f"bank-{datetime.now().strftime('%Y%m%d-%H%M')}"
    out.mkdir(parents=True, exist_ok=True)
    todo = [t for t in bank if t["expect"] in NEEDS_SOURCE and (not only or t["id"] in only)]
    rows = []
    for n, t in enumerate(todo, 1):
        query = t.get("en") or t["question"]
        res = searcher.search(query, K, typed=query)
        if res.version is None:
            raise SystemExit("No active index version - run 'python -m ingest.activate'.")
        urls = [s["url"] for s in res.sources]
        paths = list(dict.fromkeys(path_of(u) for u in urls))
        titles = {path_of(s["url"]): (s.get("title") or "")[:80] for s in res.sources}
        row = {"id": t["id"], "split": t["split"], "category": t["category"], "language": t["language"],
               "expect": t["expect"], "question": t["question"], "en": t.get("en", ""),
               "expected_source": t.get("expected_source", ""),
               "found_rank": rank_of(t.get("expected_source", ""), urls),
               "best_similarity": round(res.best_similarity, 3)}
        for j in range(3):
            row[f"suggest_{j + 1}"] = paths[j] if j < len(paths) else ""
            row[f"title_{j + 1}"] = titles.get(paths[j], "") if j < len(paths) else ""
        row.update({c: "" for c in REVIEW_COLS})
        rows.append(row)
        print(f"  {n:>3}/{len(todo)} {t['id']} {row['suggest_1'][:70]}", flush=True)
    with (out / "bank_review.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["id"])
        w.writeheader()
        w.writerows(rows)
    (out / "bank_summary.md").write_text(summary(rows), encoding="utf-8")
    print("\n" + summary(rows))
    review = out / "bank_review.csv"
    try:
        review = write_sheet(rows, out / "bank_review.xlsx")
    except ImportError:
        print("(pip install openpyxl for the ready-made Excel review file)")
    print(f"Review: {review}  |  then: python -m eval.bank_check --apply \"{review}\"")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated ids")
    ap.add_argument("--apply", help="a reviewed bank_review.csv to merge into eval/bank.json")
    ap.add_argument("--validate", action="store_true", help="only check the structure of eval/bank.json")
    ap.add_argument("--sheet", help="an earlier bank_review.csv to turn into the ready Excel file")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")       # Windows console / '> file' with Hindi text
    except Exception:
        pass
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    problems = validate(bank)
    if args.validate or problems:
        print("\n".join(problems) or f"bank.json OK: {len(bank)} questions")
        if problems:
            raise SystemExit(1)
        return
    if args.sheet:
        rows = read_review(args.sheet)
        print(f"Excel review file: {write_sheet(rows, Path(args.sheet).with_suffix('.xlsx'))}")
        return
    if args.apply:
        changed = apply_review(bank, read_review(args.apply))
        problems = validate(bank)
        if problems:
            raise SystemExit("Not saved:\n" + "\n".join(problems))
        BANK.write_text(json.dumps(bank, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        total = sum(t["status"] == "checked" for t in bank)
        print(f"Merged: {changed} rows marked checked | bank: {total}/{len(bank)} checked")
        return
    run_search(bank, {x.strip() for x in args.only.split(",")} if args.only else None)


if __name__ == "__main__":
    main()