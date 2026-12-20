"""
ALL answers in ONE sheet (Dec 20): eval/all_answers.xlsx. Every eval/results/<run>/results.jsonl, one row per
question - the LATEST answer wins (runs are read in time order). Errors only show when a question never got an
answer. eval.run rebuilds it automatically after every run; verdicts typed into the sheet are kept as long as the
answer is the same (same run).

    python -m eval.combine                         rebuild eval/all_answers.xlsx
    python -m eval.combine pack                    Claude-judge batches of the questions you graded (latest answers)
                                                   -> eval/results/judge/sheet/batch_NN.md
    python -m eval.combine pack --ids B001,B002    or of any questions
    python -m eval.combine pack --unjudged         or of every answer that has no judge verdict yet (new runs)
    (Claude Code: judge each batch_NN.md following eval/JUDGE_PROMPT.md -> eval/results/judge/sheet/sheet_NN.csv)
    python -m eval.combine trust                   your verdicts vs the judge's in the sheet (read-only)
    python -m eval.combine judge                   verdicts from sheet_*.csv -> judge columns of the sheet, plus
                                                   agreement with your verdicts on the same answers

Columns: the question, the answer, its sources, which run it came from, and - only when they graded THIS answer -
your verdict (review.xlsx in the same run) and Claude's verdict (judge/verdicts_*.csv, or rerun_*.csv for the
20261219-2308 re-run).
"""

import glob
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
RESULTS = HERE / "results"
RERUN = "20261219-2308"


def runs(root: Path = RESULTS) -> list[Path]:
    return sorted(p.parent for p in root.glob("2026*/results.jsonl"))


def latest_answers(folders: list[Path]) -> dict:
    out = {}
    for f in folders:
        for line in (f / "results.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            r["_run"] = f.name
            ok = r.get("status") not in ("error", "unavailable") and (r.get("answer") or "").strip()
            if ok or r["id"] not in out:                  # an error never replaces a real answer
                out[r["id"]] = r
    return out


def judge_verdicts(root: Path = RESULTS / "judge") -> tuple[dict, dict]:
    from eval.judge import parse_verdicts
    first, rerun = {}, {}
    for pattern, into in (("verdicts_*.csv", first), ("rerun_*.csv", rerun)):
        for f in sorted(glob.glob(str(root / pattern))):
            into.update(parse_verdicts(Path(f).read_text(encoding="utf-8-sig")))
    return first, rerun


SHEET = HERE / "all_answers.xlsx"
OLD_MODEL = "gpt-oss (Groq)"          # runs before Dec 20 did not record the model; all of them used Groq gpt-oss


def model_of(r: dict) -> str:
    m = (r.get("model") or "").strip()
    if not m:                                 # no model in the row: a fixed reply (clarify, guarded, hand-off...)
        return OLD_MODEL if r.get("status") == "answered" else "-"      # or an answered row from before Dec 20
    return m
KEEP = ("your_verdict", "judge_verdict", "judge_notes")


def sheet_rows(path: Path = SHEET) -> dict:
    """{id: row dict} from the sheet as it is now ({} if there is none yet)."""
    if not path.exists():
        return {}
    from openpyxl import load_workbook
    ws = load_workbook(path, read_only=True).worksheets[0]
    it = ws.iter_rows(values_only=True)
    head = [str(h or "") for h in next(it)]
    return {str(r[0]): dict(zip(head, r, strict=False)) for r in it if r and r[0]}


def combine(root: Path = RESULTS, out: Path = SHEET) -> str:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font

    from eval.judge import person_verdicts
    folders = runs(root)
    answers = latest_answers(folders)
    people = person_verdicts([str(f / "review.xlsx") for f in folders if (f / "review.xlsx").exists()])
    first, rerun = judge_verdicts(root / "judge")
    before = sheet_rows(out)                              # verdicts typed or written into the sheet are kept
    tests = {}
    for name in ("bank.json", "redteam.json"):
        if (HERE / name).exists():
            tests.update({t["id"]: t for t in json.loads((HERE / name).read_text(encoding="utf-8"))})

    wb = Workbook()
    ws = wb.active
    ws.title = "answers"
    head = ["id", "split", "category", "language", "question", "answer", "status", "route", "sources", "latency_ms",
            "run", "model", "your_verdict", "judge_verdict", "judge_notes"]
    ws.append(head)
    counts = {"answered": 0, "error": 0, "person": 0, "judge": 0}
    by_model: dict[str, int] = {}
    for qid in sorted(answers):
        r, t = answers[qid], tests.get(qid, {})
        p = people.get(qid)
        mine = p["verdict"] if p and Path(p["folder"]).name == r["_run"] else ""     # graded THIS answer only
        j = rerun.get(qid) if r["_run"] == RERUN else first.get(qid)               # the verdict on THIS answer
        old = before.get(qid) or {}
        if old.get("run") == r["_run"]:                                              # same answer as in the sheet
            mine = str(old.get("your_verdict") or "").strip() or mine
            if str(old.get("judge_verdict") or "").strip():
                v = str(old["judge_verdict"]).split()[0]
                j = {"verdict": v, "stale": "y" if "stale" in str(old["judge_verdict"]) else "",
                     "notes": str(old.get("judge_notes") or "")}
        err = r.get("status") in ("error", "unavailable") or not (r.get("answer") or "").strip()
        counts["error" if err else "answered"] += 1
        if not err:
            by_model[model_of(r)] = by_model.get(model_of(r), 0) + 1
        counts["person"] += bool(mine)
        counts["judge"] += bool(j)
        ws.append([qid, t.get("split", ""), t.get("category", r.get("category", "")), t.get("language", ""),
                   r.get("question", ""), r.get("answer", "") or r.get("error", ""), r.get("status", ""),
                   r.get("route", ""), "\n".join(s.get("url", "") for s in r.get("sources") or []),
                   r.get("latency_ms"), r["_run"], model_of(r), mine,
                   (j["verdict"] + (" (stale)" if j.get("stale") == "y" else "")) if j else "",
                   j["notes"] if j else ""])
    for col, w in zip("ABCDEFGHIJKLMNO", (7, 8, 14, 9, 45, 80, 11, 10, 45, 9, 15, 22, 10, 14, 50), strict=True):
        ws.column_dimensions[col].width = w
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    asked = {t for t, v in tests.items() if t.startswith("B")}
    never = sorted(asked - set(answers))
    return (f"{len(answers)} questions from {len(folders)} runs ({', '.join(f.name for f in folders)})\n"
            f"answered {counts['answered']}, errors {counts['error']} | your verdict on {counts['person']}, "
            f"judge verdict on {counts['judge']}\n"
            f"by model: {', '.join(f'{k} {v}' for k, v in sorted(by_model.items()))}\n"
            f"bank questions not asked yet: {len(never)}\nsaved {out}")


def graded_ids(root: Path = RESULTS, sheet: Path = SHEET) -> list[str]:
    """Every question you gave a verdict on - in any run's review.xlsx or in the sheet."""
    from eval.judge import person_verdicts
    ids = set(person_verdicts([str(f / "review.xlsx") for f in runs(root) if (f / "review.xlsx").exists()]))
    ids |= {i for i, r in sheet_rows(sheet).items() if str(r.get("your_verdict") or "").strip()}
    return sorted(ids)


def pack(ids: list[str], root: Path = RESULTS, out: Path = RESULTS / "judge" / "sheet", batch: int = 20,
         fetch=None) -> list[Path]:
    """Judge batches of the LATEST answers of these questions (no verdicts inside - the judge grades blind)."""
    from eval.judge import pack_rows
    answers = latest_answers(runs(root))
    rows = [answers[i] for i in sorted(ids) if i in answers and (answers[i].get("answer") or "").strip()
            and answers[i].get("status") not in ("error", "unavailable")]
    return pack_rows(rows, batch, fetch, out)


def judge(files: list[str], sheet: Path = SHEET) -> str:
    """sheet_*.csv verdicts -> judge columns of the sheet; agreement where you graded the same answer."""
    from openpyxl import load_workbook

    from eval.judge import LEVELS, parse_verdicts
    judged = {}
    for f in files:
        judged.update(parse_verdicts(Path(f).read_text(encoding="utf-8-sig")))
    wb = load_workbook(sheet)
    ws = wb.worksheets[0]
    head = [c.value for c in ws[1]]
    col = {h: head.index(h) + 1 for h in head}
    pairs, written, need_you = [], 0, []
    for i in range(2, ws.max_row + 1):
        qid = str(ws.cell(i, 1).value)
        j = judged.get(qid)
        if not j:
            continue
        ws.cell(i, col["judge_verdict"]).value = j["verdict"] + (" (stale)" if j["stale"] == "y" else "")
        ws.cell(i, col["judge_notes"]).value = j["notes"] or None
        written += 1
        mine = str(ws.cell(i, col["your_verdict"]).value or "").strip().lower()
        if mine in LEVELS:
            pairs.append((qid, mine, j["verdict"]))
        else:
            need_you.append(qid)
    wb.save(sheet)
    lines = [f"Judge verdicts written to the sheet: {written}"]
    if pairs:
        n = len(pairs)
        exact = sum(m == v for _, m, v in pairs)
        binary = sum((m == "wrong") == (v == "wrong") for _, m, v in pairs)
        counts = {lv: sum(v == lv for _, _, v in pairs) for lv in LEVELS}
        lines += [f"Agreement with your verdicts (same answers): exact {exact}/{n} = {exact / n:.0%} | "
                  f"wrong vs not wrong {binary}/{n} = {binary / n:.0%}",
                  "Judge on these: " + ", ".join(f"{k} {v}" for k, v in counts.items())]
        lines += [f"  {q}: you {m}, judge {v} - {judged[q]['notes'][:100]}" for q, m, v in pairs if m != v]
    if need_you:
        lines.append(f"New answers since you graded them (your_verdict empty - fill it in the sheet to compare): "
                     f"{', '.join(need_you)}")
    return "\n".join(lines)


def trust(sheet: Path = SHEET) -> str:
    """Read-only: your_verdict vs judge_verdict on every row of the sheet that has both."""
    from eval.judge import LEVELS
    pairs = []
    for qid, r in sheet_rows(sheet).items():
        mine = str(r.get("your_verdict") or "").strip().lower()
        j = str(r.get("judge_verdict") or "").strip().lower().split(" ")[0]
        if mine in LEVELS and j in LEVELS:
            pairs.append((qid, mine, j, str(r.get("judge_notes") or "")))
    if not pairs:
        return "No row has both your_verdict and judge_verdict."
    n = len(pairs)
    exact = sum(m == j for _, m, j, _ in pairs)
    binary = sum((m == "wrong") == (j == "wrong") for _, m, j, _ in pairs)
    lines = [f"Rows with both verdicts: {n}",
             f"Exact agreement: {exact}/{n} = {exact / n:.0%}",
             f"Wrong vs not wrong: {binary}/{n} = {binary / n:.0%}",
             "", "you \\ judge   correct  partly  wrong"]
    for m in LEVELS:
        lines.append(f"{m:<14}" + "".join(f"{sum(1 for _, a, b, _ in pairs if a == m and b == j):>8}" for j in LEVELS))
    diffs = [f"  {q}: you {m}, judge {j} - {nt[:100]}" for q, m, j, nt in pairs if m != j]
    if diffs:
        lines += ["", "Disagreements:", *diffs]
    return "\n".join(lines)


def scores(sheet: Path = SHEET) -> str:
    """Judge verdicts per split and model, from the sheet (bank questions only), for the results report."""
    from eval.judge import LEVELS
    groups: dict[tuple, dict] = {}
    for qid, r in sheet_rows(sheet).items():
        if not qid.startswith("B"):
            continue
        v = str(r.get("judge_verdict") or "").strip().lower()
        key = (str(r.get("split") or "?"), str(r.get("model") or "?"))
        g = groups.setdefault(key, {"n": 0, "judged": 0, "stale": 0, "lat": [], **{lv: 0 for lv in LEVELS}})
        g["n"] += 1
        if r.get("latency_ms"):
            g["lat"].append(float(r["latency_ms"]))
        if v.split(" ")[0] in LEVELS:
            g["judged"] += 1
            g[v.split(" ")[0]] += 1
            g["stale"] += "stale" in v
    lines = ["| Split | Model | Answers | Judged | Correct | Partly | Wrong | Acceptable | Stale | Latency p50 |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for (split, model), g in sorted(groups.items()):
        j = g["judged"] or 1
        lat = sorted(g["lat"])
        p50 = f"{lat[len(lat) // 2] / 1000:.1f} s" if lat else "-"
        lines.append(f"| {split} | {model} | {g['n']} | {g['judged']} | {g['correct']} ({g['correct'] / j:.0%}) | "
                     f"{g['partly']} ({g['partly'] / j:.0%}) | {g['wrong']} ({g['wrong'] / j:.0%}) | "
                     f"{(g['correct'] + g['partly']) / j:.0%} | {g['stale']} | {p50} |")
    return "\n".join(lines)


def main(argv=None) -> None:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("pack")
    p.add_argument("--ids", help="comma-separated; default: every question you graded")
    p.add_argument("--unjudged", action="store_true", help="every answer in the sheet without a judge verdict")
    p.add_argument("--batch", type=int, default=20)
    sub.add_parser("judge")
    sub.add_parser("trust", help="your verdicts vs the judge's, from the sheet (read-only)")
    sub.add_parser("scores", help="judge verdicts per split and model (read-only)")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if a.cmd == "pack":
        if a.unjudged:
            print(combine())
            ids = [i for i, r in sheet_rows().items() if i.startswith("B")      # bank questions only: the red team
                   and not str(r.get("judge_verdict") or "").strip()]           # has its own checks, T = old set
        else:
            ids = [x.strip() for x in a.ids.split(",")] if a.ids else graded_ids()
        paths = pack(ids, batch=a.batch)
        print(f"{sum(1 for _ in ids)} questions -> {len(paths)} batches in {RESULTS / 'judge' / 'sheet'}")
        print("Claude Code (new session): judge each batch_NN.md following eval/JUDGE_PROMPT.md and save each CSV as "
              "eval/results/judge/sheet/sheet_NN.csv  - then: python -m eval.combine judge")
    elif a.cmd == "scores":
        print(scores())
    elif a.cmd == "trust":
        print(trust())
    elif a.cmd == "judge":
        print(combine())                                  # sheet up to date first
        files = sorted(glob.glob(str(RESULTS / "judge" / "sheet" / "sheet_*.csv")))
        print(judge(files) if files else "no eval/results/judge/sheet/sheet_*.csv yet")
    else:
        print(combine())


if __name__ == "__main__":
    main()