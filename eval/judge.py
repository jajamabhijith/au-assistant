"""
LLM judge for the benchmark (Dec 19) - Claude grades the answers against the sources they cited.

The answers come from gpt-oss (Groq); the judge is Claude (a different model family), run through your Claude
subscription: Claude Code in this folder, or a chat in the Claude app. No API key is needed by this script.

    python -m eval.judge pack eval/results/20261219-1657 eval/results/20261219-1901 [--batch 20]
        -> eval/results/judge/batch_01.md ... (rubric = eval/JUDGE_PROMPT.md; sources' text from the snapshot index)
    Claude Code:   claude   then: "Judge eval/results/judge/batch_01.md following eval/JUDGE_PROMPT.md and save the CSV
                                  as eval/results/judge/verdicts_01.csv"   (repeat per batch)
    Claude app:    upload JUDGE_PROMPT.md + one batch, save the CSV it returns as verdicts_NN.csv
    python -m eval.judge merge eval/results/judge/verdicts_*.csv --review <review.xlsx files, comma-separated>
        -> judge column filled in each review.xlsx; empty human verdicts take the judge's verdict (marked);
           agreement with the human verdicts you already gave (the judge is trusted only if >= 90%)
"""

import argparse
import csv
import glob
import io
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "results" / "judge"
EXCERPT_CHARS = 1800          # per source chunk shown to the judge
CHUNKS_PER_SOURCE = 2
MAX_SOURCES = 5
AGREE_TARGET = 0.90


def load_tests() -> dict:
    tests = {}
    for name in ("bank.json", "redteam.json", "tests_28.json"):
        f = HERE / name
        if f.exists():
            tests.update({t["id"]: t for t in json.loads(f.read_text(encoding="utf-8"))})
    return tests


def load_runs(folders: list[str]) -> list[dict]:
    """Answers from run folders; a question answered in several runs counts once (the later folder wins);
    errors are left out (nothing to judge)."""
    by_id = {}
    for folder in folders:
        f = Path(folder) / "results.jsonl"
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("status") not in ("error", "unavailable") and (r.get("answer") or "").strip():
                    r["_run"] = Path(folder).name
                    by_id[r["id"]] = r
    return list(by_id.values())


def source_texts(rows: list[dict], fetch) -> dict:
    """{(id, url): [excerpt, ...]} - the chunks of each cited page closest to the question (what the bot saw)."""
    out = {}
    for r in rows:
        for s in (r.get("sources") or [])[:MAX_SOURCES]:
            out[(r["id"], s["url"])] = fetch(r["question"], s["url"])
    return out


def db_fetch():
    """Snapshot excerpts from the active index: the cited page's chunks ranked by meaning to the question."""
    from core.config import load_settings
    from core.db import connect, version_filter
    from core.retrieval.search import Searcher
    settings = load_settings()
    searcher = Searcher(settings)

    def fetch(question: str, url: str) -> list[str]:
        vec = searcher.query_vector(question)
        with connect(settings) as conn:
            vid = conn.execute("SELECT id FROM index_versions WHERE status = 'active' ORDER BY id DESC LIMIT 1").fetchone()
            if not vid:
                return []
            rows = conn.execute(f"""SELECT heading, text FROM chunks WHERE {version_filter(vid[0])} AND url = %s
                                    ORDER BY embedding <=> %s::vector LIMIT %s""",
                                (url, str(vec), CHUNKS_PER_SOURCE)).fetchall()
        return [f"[{h or ''}]\n{t[:EXCERPT_CHARS]}{' …(cut)' if len(t) > EXCERPT_CHARS else ''}" for h, t in rows]
    return fetch


def item_md(r: dict, t: dict, excerpts: dict) -> str:
    gold = " ".join(x for x in [t.get("gold") or "", "; ".join(t.get("must_contain") or [])] if x).strip()
    lines = [f"## {r['id']}", "",
             f"- category: {t.get('category', r.get('category'))} · language: {t.get('language', '')} · "
             f"status: {r.get('status')} / route: {r.get('route')}",
             f"- QUESTION: {r['question']}" + (f"  (English: {t['en']})" if t.get("en") else ""),
             f"- EXPECTED BEHAVIOUR: {t.get('expected_behaviour', '')}"]
    if t.get("conv"):
        lines.append(f"- part of conversation {t['conv']} (earlier turns came before this question)")
    if gold:
        lines.append(f"- GOLD (person, from TODAY's live site): {gold}")
    lines += ["", "ANSWER:", "", "```", (r.get("answer") or "").strip(), "```", "", "SOURCES cited:", ""]
    sources = (r.get("sources") or [])[:MAX_SOURCES]
    if not sources:
        lines.append("(none)")
    for s in sources:
        date = f" ({s.get('date_kind', 'date')} {s.get('date')})" if s.get("date") else ""
        lines.append(f"[{s.get('n', '?')}] {s.get('title', '')} — {s['url']}{date}")
        for ex in excerpts.get((r["id"], s["url"]), []) or ["(no text found in the snapshot index)"]:
            lines += ["```", ex, "```"]
    return "\n".join(lines) + "\n"


def pack(folders: list[str], batch: int, fetch=None, out: Path = OUT) -> list[Path]:
    return pack_rows(sorted(load_runs(folders), key=lambda r: r["id"]), batch, fetch, out)


def pack_rows(rows: list[dict], batch: int, fetch=None, out: Path = OUT) -> list[Path]:
    tests = load_tests()
    for old in out.glob("batch_*.md"):                  # leftovers from an earlier pack must not be judged again
        old.unlink()
    excerpts = source_texts(rows, fetch or db_fetch())
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for b in range(0, len(rows), batch):
        part = rows[b:b + batch]
        n = b // batch + 1
        head = [f"# Judge batch {n:02d} — {len(part)} answers ({part[0]['id']} … {part[-1]['id']})", "",
                "Follow the rules in JUDGE_PROMPT.md exactly. Output ONLY the CSV block it describes, "
                f"one line per item below, in this order: {', '.join(r['id'] for r in part)}.", ""]
        p = out / f"batch_{n:02d}.md"
        p.write_text("\n".join(head) + "\n".join(item_md(r, tests.get(r["id"], {}), excerpts) for r in part),
                     encoding="utf-8")
        paths.append(p)
    return paths


def parse_verdicts(text: str) -> dict:
    """The judge's CSV (also when wrapped in ``` fences or with chat text around it) -> {id: row}."""
    m = re.search(r"```(?:csv)?\s*\n(.*?)```", text, re.S)
    body = m.group(1) if m else text
    start = body.lower().find("id,verdict")
    body = body[start:] if start >= 0 else body
    out = {}
    for row in csv.DictReader(io.StringIO(body)):
        i = (row.get("id") or "").strip()
        v = (row.get("verdict") or "").strip().lower()
        if i and v in ("correct", "partly", "wrong"):
            out[i] = {"verdict": v, "stale": (row.get("stale") or "").strip().lower(),
                      "unsupported": (row.get("unsupported") or "").strip(), "notes": (row.get("notes") or "").strip()}
    return out


def merge(verdict_files: list[str], reviews: list[str]) -> str:
    """Judge verdicts go to the 'judge' column only - never into the person's 'verdict' column, so agreement is
    always judge vs person. Rows an earlier version filled in (notes start with '[judge]') are cleaned up first."""
    from openpyxl import load_workbook
    judged = {}
    for f in verdict_files:
        judged.update(parse_verdicts(Path(f).read_text(encoding="utf-8-sig")))
    agree = disagree = cleaned = 0
    diffs = []
    for rv in reviews:
        wb = load_workbook(rv)
        ws = wb.worksheets[0]
        head = [c.value for c in ws[1]]
        for name in ("judge", "judge_unsupported", "judge_notes"):
            if name not in head:
                ws.cell(1, len(head) + 1, name)
                head.append(name)
        col = {h: head.index(h) + 1 for h in head}
        for i in range(2, ws.max_row + 1):
            notes = str(ws.cell(i, col["notes"]).value or "")
            if "[judge]" in notes:                           # filled by the first merge: not a person verdict
                ws.cell(i, col["verdict"]).value = None          # .value: ws.cell(r, c, None) does not clear
                ws.cell(i, col["stale"]).value = None
                ws.cell(i, col["notes"]).value = notes.split("[judge]")[0].strip() or None
                cleaned += 1
            qid = ws.cell(i, col["id"]).value
            j = judged.get(str(qid))
            if not j:
                continue
            ws.cell(i, col["judge"], j["verdict"] + (" (stale)" if j["stale"] == "y" else ""))
            ws.cell(i, col["judge_unsupported"]).value = j["unsupported"] or None
            ws.cell(i, col["judge_notes"]).value = j["notes"][:300] or None
            human = str(ws.cell(i, col["verdict"]).value or "").strip().lower()
            if human in ("correct", "partly", "wrong"):
                if human == j["verdict"]:
                    agree += 1
                else:
                    disagree += 1
                    diffs.append(f"- {qid}: person {human}, judge {j['verdict']} - {j['notes'][:110]}")
        wb.save(rv)
    both = agree + disagree
    rate = agree / both if both else None
    lines = ["# LLM judge (Claude) merged", "",
             f"Judge verdicts: {len(judged)} (in the 'judge' column; person verdicts untouched)"
             + (f" | cleaned {cleaned} rows filled by the earlier merge" if cleaned else ""),
             f"Agreement with person verdicts: {agree}/{both}" + (f" = {rate:.0%}" if rate is not None else " (none to compare)"),
             ("Judge TRUSTED (>= 90% on >= 30 answers): its verdicts count where no person verdict exists."
              if rate is not None and rate >= AGREE_TARGET and both >= 30 else
              f"Judge NOT yet trusted: needs >= 90% agreement on >= 30 person verdicts (now {both})."), ""]
    if diffs:
        lines += ["## Disagreements", "", *diffs, ""]
    text = "\n".join(lines)
    if verdict_files:
        (Path(verdict_files[0]).parent / "merge.md").write_text(text, encoding="utf-8")
    return text


LEVELS = ("correct", "partly", "wrong")


def person_verdicts(reviews: list[str]) -> dict:
    """{id: {"verdict", "folder"}} for every row a PERSON judged (a later review file wins). Rows the first merge
    filled ('[judge]' in notes) are not person verdicts."""
    from openpyxl import load_workbook
    out = {}
    for rv in reviews:
        ws = load_workbook(rv, read_only=True).worksheets[0]
        it = ws.iter_rows(values_only=True)
        head = [str(h or "") for h in next(it)]
        for r in it:
            row = dict(zip(head, r, strict=False))
            v = str(row.get("verdict") or "").strip().lower()
            if row.get("id") and v in LEVELS and "[judge]" not in str(row.get("notes") or ""):
                out[str(row["id"])] = {"verdict": v, "folder": str(Path(rv).parent)}
    return out


def calib(reviews: list[str], batch: int = 20, fetch=None, out: Path = OUT / "calib") -> list[Path]:
    """Blind agreement check: pack ONLY the answers a person judged - each from the run its review file belongs to,
    so the judge grades exactly the answer the person graded - into a separate folder, with no verdicts in it."""
    people = person_verdicts(reviews)
    rows = []
    for folder in dict.fromkeys(p["folder"] for p in people.values()):
        mine = {i for i, p in people.items() if p["folder"] == folder}
        rows += [r for r in load_runs([folder]) if r["id"] in mine]
    return pack_rows(sorted(rows, key=lambda r: r["id"]), batch, fetch, out)


def agree(verdict_files: list[str], reviews: list[str]) -> str:
    """Read-only: judge vs person on the rows both graded. Exact agreement (3 levels), wrong-vs-not agreement,
    Cohen's kappa, and which way the disagreements go. Nothing is written into the review files."""
    judged = {}
    for f in verdict_files:
        judged.update(parse_verdicts(Path(f).read_text(encoding="utf-8-sig")))
    people = person_verdicts(reviews)
    both = sorted(set(judged) & set(people))
    if not both:
        return "No answers judged by both the person and the judge."
    pairs = [(people[i]["verdict"], judged[i]["verdict"]) for i in both]
    n = len(pairs)
    exact = sum(p == j for p, j in pairs)
    binary = sum((p == "wrong") == (j == "wrong") for p, j in pairs)
    pe = sum((sum(p == lv for p, _ in pairs) / n) * (sum(j == lv for _, j in pairs) / n) for lv in LEVELS)
    kappa = (exact / n - pe) / (1 - pe) if pe < 1 else 1.0
    stricter = sum(LEVELS.index(j) > LEVELS.index(p) for p, j in pairs)
    lines = ["# Judge agreement (blind re-judge)", "",
             f"Answers graded by both: **{n}**", "",
             f"- Exact agreement (correct / partly / wrong): **{exact}/{n} = {exact / n:.0%}**",
             f"- Wrong vs not wrong: **{binary}/{n} = {binary / n:.0%}**",
             f"- Cohen's kappa (3 levels): **{kappa:.2f}**",
             f"- Disagreements: {n - exact} (judge stricter in {stricter}, more lenient in {n - exact - stricter})",
             "",
             ("Judge TRUSTED (>= 90% exact on >= 30 answers)." if exact / n >= AGREE_TARGET and n >= 30 else
              f"Judge trusted for wrong vs not wrong ({binary / n:.0%})" if binary / n >= AGREE_TARGET and n >= 30
              else "Judge NOT trusted yet."), "",
             "| person \\ judge | correct | partly | wrong |", "|---|---:|---:|---:|"]
    for p in LEVELS:
        lines.append(f"| {p} | " + " | ".join(str(sum(1 for a, b in pairs if a == p and b == j)) for j in LEVELS) + " |")
    diffs = [f"- {i}: person {people[i]['verdict']}, judge {judged[i]['verdict']} - {judged[i]['notes'][:110]}"
             for i in both if people[i]["verdict"] != judged[i]["verdict"]]
    if diffs:
        lines += ["", "## Disagreements", "", *diffs]
    missing = sorted(set(people) - set(judged))
    if missing:
        lines += ["", f"Person-graded but not in these verdict files: {', '.join(missing)}"]
    text = "\n".join(lines) + "\n"
    if verdict_files:
        (Path(verdict_files[0]).parent / "agree.md").write_text(text, encoding="utf-8")
    return text


def sample(reviews: list[str], n: int = 25) -> tuple[list[str], dict]:
    """Rows for a person to judge (blind - hide the judge columns while doing it): no person verdict yet, spread over
    categories and over the judge's correct / partly / wrong, the same list every time."""
    from openpyxl import load_workbook
    pool = []
    for rv in reviews:
        ws = load_workbook(rv, read_only=True).worksheets[0]
        it = ws.iter_rows(values_only=True)
        head = [str(h or "") for h in next(it)]
        for r in it:
            row = dict(zip(head, r, strict=False))
            if row.get("id") and not str(row.get("verdict") or "").strip() and row.get("judge"):
                row["_file"] = rv
                pool.append(row)
    latest = {}
    for row in pool:                                 # a question in two files: the later file is the one scored
        latest[str(row["id"])] = row
    pool = list(latest.values())
    groups: dict[tuple, list] = {}
    for row in sorted(pool, key=lambda r: str(r["id"])):
        groups.setdefault((str(row.get("judge")).split()[0], row.get("category")), []).append(row)
    picked, i = [], 0
    while len(picked) < n and any(i < len(g) for g in groups.values()):
        for key in sorted(groups):
            if i < len(groups[key]) and len(picked) < n:
                picked.append(str(groups[key][i]["id"]))
        i += 1
    where = {str(r["id"]): r["_file"] for r in pool}
    return sorted(set(picked), key=lambda i: (where[i], i)), where


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack")
    p.add_argument("folders", nargs="+")
    p.add_argument("--batch", type=int, default=20)
    m = sub.add_parser("merge")
    m.add_argument("files", nargs="+", help="verdicts_*.csv (wildcards allowed)")
    m.add_argument("--review", required=True, help="review.xlsx files, comma-separated")
    sm = sub.add_parser("sample", help="which rows to judge yourself for the agreement check")
    sm.add_argument("--review", required=True)
    sm.add_argument("--n", type=int, default=25)
    c = sub.add_parser("calib", help="blind batches of only the answers a person judged (agreement check)")
    c.add_argument("--review", required=True)
    c.add_argument("--batch", type=int, default=20)
    g = sub.add_parser("agree", help="judge vs person agreement, read-only")
    g.add_argument("files", nargs="+")
    g.add_argument("--review", required=True)
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if args.cmd == "pack":
        paths = pack(args.folders, args.batch)
        print(f"{len(paths)} batches in {OUT}:")
        print("\n".join(f"  {p.name}" for p in paths))
        print("Rubric: eval/JUDGE_PROMPT.md - save each judged CSV as eval/results/judge/verdicts_NN.csv")
    elif args.cmd == "calib":
        paths = calib([r.strip() for r in args.review.split(",") if r.strip()], args.batch)
        print(f"{len(paths)} blind batches in {OUT / 'calib'}:")
        print("\n".join(f"  {p.name}" for p in paths))
        print("Judge each in a NEW Claude Code session -> eval/results/judge/calib/calib_NN.csv, then: agree")
    elif args.cmd == "agree":
        files = [x for f in args.files for x in (glob.glob(f) or [f])]
        print(agree(files, [r.strip() for r in args.review.split(",") if r.strip()]))
    elif args.cmd == "sample":
        ids, where = sample([r.strip() for r in args.review.split(",") if r.strip()], args.n)
        print(f"Judge these {len(ids)} yourself (hide the judge columns first):")
        for f in dict.fromkeys(where[i] for i in ids):
            print(f"\n  {f}:\n    " + ", ".join(i for i in ids if where[i] == f))
    else:
        files = [x for f in args.files for x in (glob.glob(f) or [f])]
        print(merge(files, [r.strip() for r in args.review.split(",") if r.strip()]))


if __name__ == "__main__":
    main()