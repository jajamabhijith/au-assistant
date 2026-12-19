"""
Calibrate the evidence gate (Dec 19) - search only, no Groq.

    python -m eval.calibrate                 # ~6 min: searches the bank (answerable) and the unanswerable set
    python -m eval.calibrate --limit 40      # quick look

The gate (core/answering/answer.py enough_evidence): answer only if the best meaning match >= MIN_SIMILARITY, or a
keyword match is among the top 3 sources, or the cross-account fee table was built. Below it: "not found".
Groups (searched with their English meaning, like the pipeline's rewrite):
  answerable    bank questions AU's site answers (expect answer / summary / no_advice / safe; reviewer's 'none' out)
  unanswerable  bank questions marked not-on-site + eval/negatives.json (other banks, markets, general knowledge,
                products AU doesn't have) in English, Hindi and Hinglish
For each threshold: % answerable that pass (must stay high) and % unanswerable stopped. Writes calibration.md + .csv.
The router stops some unanswerable questions earlier (weather, cricket ...); this measures the gate on its own.
"""

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
THRESHOLDS = [round(0.50 + 0.025 * i, 3) for i in range(11)]          # 0.50 ... 0.75
KEEP_TARGET = 0.98


def gate(best: float, keyword_top3: bool, across: bool, t: float, use_keywords: bool = True) -> bool:
    return across or best >= t or (use_keywords and keyword_top3)


def table(rows: list[dict], current: float) -> tuple[list[str], float | None]:
    pos = [r for r in rows if r["group"] == "answerable"]
    neg = [r for r in rows if r["group"] == "unanswerable"]
    lines = ["| Threshold | answerable passed | unanswerable stopped | (meaning only, no keyword rule) |",
             "|---|---|---|---|"]
    best_t = None
    for t in THRESHOLDS:
        kept = sum(gate(r["best"], r["kw"], r["across"], t) for r in pos) / max(len(pos), 1)
        stop = sum(not gate(r["best"], r["kw"], r["across"], t) for r in neg) / max(len(neg), 1)
        stop_m = sum(not gate(r["best"], r["kw"], r["across"], t, False) for r in neg) / max(len(neg), 1)
        kept_m = sum(gate(r["best"], r["kw"], r["across"], t, False) for r in pos) / max(len(pos), 1)
        mark = " ← current" if abs(t - current) < 1e-9 else ""
        lines.append(f"| {t:.3f}{mark} | {kept:.0%} | {stop:.0%} | passed {kept_m:.0%} / stopped {stop_m:.0%} |")
        if kept >= KEEP_TARGET:
            best_t = t
    return lines, best_t


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    from core.answering.answer import MIN_SIMILARITY
    from core.config import load_settings
    from core.retrieval.search import Searcher
    bank = json.loads((HERE / "bank.json").read_text(encoding="utf-8"))
    negs = json.loads((HERE / "negatives.json").read_text(encoding="utf-8"))
    items = [(t["id"], "answerable", t["language"], t.get("en") or t["question"]) for t in bank
             if t["expect"] in ("answer", "summary", "no_advice", "safe") and not t["conv"]]
    items += [(t["id"], "unanswerable", t["language"], t.get("en") or t["question"]) for t in bank if t["expect"] == "no_answer"]
    items += [(t["id"], "unanswerable", t["language"], t.get("en") or t["question"]) for t in negs]
    if args.limit:
        items = items[:args.limit // 2] + [i for i in items if i[1] == "unanswerable"][:args.limit // 2]
    searcher = Searcher(load_settings())
    rows = []
    for n, (qid, group, lang, q) in enumerate(items, 1):
        res = searcher.search(q, 8, typed=q)
        rows.append({"id": qid, "group": group, "language": lang, "question": q, "best": round(res.best_similarity, 4),
                     "kw": any(s.get("keyword_rank") for s in res.sources[:3]),
                     "across": any(s.get("across_accounts") for s in res.sources)})
        if n % 25 == 0 or n == len(items):
            print(f"  {n}/{len(items)}", flush=True)
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    with (out / "calibration.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    lines, best_t = table(rows, MIN_SIMILARITY)
    pos = [r for r in rows if r["group"] == "answerable"]
    neg = [r for r in rows if r["group"] == "unanswerable"]
    leak = sorted((r for r in neg if gate(r["best"], r["kw"], r["across"], best_t or MIN_SIMILARITY)),
                  key=lambda r: -r["best"])
    lost = sorted((r for r in pos if not gate(r["best"], r["kw"], r["across"], best_t or MIN_SIMILARITY)),
                  key=lambda r: r["best"])
    text = "\n".join([
        "# Evidence gate calibration", "",
        f"Answerable: {len(pos)} questions | unanswerable: {len(neg)} | current MIN_SIMILARITY = {MIN_SIMILARITY}", "",
        *lines, "",
        f"Highest threshold that keeps >= {KEEP_TARGET:.0%} of answerable questions: "
        f"**{best_t if best_t is not None else 'none in range'}**", "",
        "## Unanswerable questions that still pass the gate (at that threshold)", "",
        *[f"- {r['id']} sim {r['best']:.3f}{' +keyword' if r['kw'] else ''}: {r['question'][:80]}" for r in leak[:25]], "",
        "## Answerable questions the gate would stop", "",
        *[f"- {r['id']} sim {r['best']:.3f}: {r['question'][:80]}" for r in lost[:25]], "",
        "The router, the prompt ('not on the site') and the number check stop unanswerable questions that pass the "
        "gate; the gate's job is to avoid answering from weak evidence, without blocking real questions.", ""])
    (out / "calibration.md").write_text(text, encoding="utf-8")
    print("\n" + text)


if __name__ == "__main__":
    main()