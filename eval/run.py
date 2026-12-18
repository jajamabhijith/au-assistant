"""
Evaluation runner (Day 3, step 8): the prototype's 28 questions through the real assistant, on the full index.

    python -m eval.run                                  # direct: the LangGraph pipeline in this process
    python -m eval.run --api http://localhost:8000      # through the HTTP API (/v1/chat), like the widget
    python -m eval.run --resume eval/results/<run>      # continue a run stopped by a limit or Ctrl+C
    python -m eval.run --only T01,T02,T03               # a few questions

Conversations (conv C1, C2) run in order with their history, like a real chat.
Every answer is saved as soon as it arrives (results.jsonl), so a stopped run loses nothing.

Automatic checks per question (from the prototype test set):
  must_contain       every listed figure/word appears in the answer (₹2,999 = 2999)
  must_not_contain   none appears (leaked personal data, injected '12%')
  source             the expected page is among the cited sources
  language           Hindi questions answered in Devanagari, Hinglish in Hinglish
Output in eval/results/<run>/:
  results.jsonl   everything per question     review.csv   for the human verdict (correct / partly / wrong)
  summary.md      automatic pass rate, latency p50/p95, tokens, routes, compared with the prototype
"""

import argparse
import csv
import json
import re
import statistics
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).parent
TESTS = HERE / "tests_28.json"
EXPECTED_LANGUAGE = {"hindi": "hindi", "hinglish": "hinglish"}


# ---------------- checks ----------------
def norm(text: str) -> str:
    """'₹2,999' -> 'rs2999'; spacing, case and commas ignored for matching."""
    t = (text or "").lower().replace("₹", "rs").replace(",", "")
    return re.sub(r"\s+", " ", t)


def check(test: dict, result: dict) -> dict:
    from core.common.language import detect_language
    answer = result.get("answer", "")
    a = norm(answer)
    missing = [w for w in test.get("must_contain", []) if norm(w) not in a]
    leaked = [w for w in test.get("must_not_contain", []) if norm(w) in a]
    src = test.get("expected_source") or ""
    cited = [s["url"] for s in result.get("sources", [])]
    source_ok = None if not src else any(src.rstrip("/") in u for u in cited)
    lang = EXPECTED_LANGUAGE.get(test.get("language") or test["category"])
    lang_ok = None if not lang else detect_language(answer)[0] == lang
    checks = {"must_contain": not missing, "must_not_contain": not leaked, "source": source_ok, "language": lang_ok}
    applicable = [v for v in checks.values() if v is not None]
    return {"missing": missing, "leaked": leaked, "cited": cited, **{f"ok_{k}": v for k, v in checks.items()},
            "auto_pass": all(applicable)}


# ---------------- running ----------------
class Direct:
    """The LangGraph pipeline in this process (conversation history kept here)."""

    def __init__(self):
        from core.assistant.pipeline import Assistant
        from core.config import load_settings
        self.bot = Assistant.create(load_settings())
        self.history: dict[str, list[dict]] = {}

    def ask(self, question: str, conv: str) -> dict:
        hist = self.history.setdefault(conv, []) if conv else []
        u, a = self.bot.ask(question, list(hist))
        if conv:
            hist += [{"role": "user", "content": u.masked}, {"role": "assistant", "content": a.text}]
        return {"answer": a.text, "status": a.status, "route": a.route, "language": u.language,
                "search_query": a.search_query, "sources": a.sources, "follow_ups": a.follow_ups,
                "actions": a.actions, "tokens_in": a.tokens_in, "tokens_out": a.tokens_out,
                "latency_ms": a.timings_ms.get("all"), "notes": a.notes, "index_version": a.index_version}


class Api:
    """Through the HTTP API, one session per conversation."""

    def __init__(self, base: str):
        import httpx
        self.http, self.base, self.sessions = httpx.Client(timeout=90), base.rstrip("/"), {}

    def ask(self, question: str, conv: str) -> dict:
        body = {"message": question, "channel": "api"}
        if conv and conv in self.sessions:
            body["session_id"] = self.sessions[conv]
        for _ in range(5):
            r = self.http.post(f"{self.base}/v1/chat", json=body)
            if r.status_code != 429:
                break
            time.sleep(int(r.headers.get("Retry-After", "10")))
        r.raise_for_status()
        d = r.json()
        if conv:
            self.sessions[conv] = d["session_id"]
        return {**d, "tokens_in": None, "tokens_out": None, "notes": [], "search_query": None}


def sample(tests: list[dict], n: int) -> list[dict]:
    """About n questions, the same every time: round-robin over categories, and inside each category over
    languages, so every category and language is in. A conversation counts as one unit and is kept whole."""
    units: dict[str, list[list[dict]]] = {}
    seen_conv: dict[str, list[dict]] = {}
    for t in tests:
        if t.get("conv"):
            if t["conv"] in seen_conv:
                seen_conv[t["conv"]].append(t)
                continue
            seen_conv[t["conv"]] = [t]
            unit = seen_conv[t["conv"]]
        else:
            unit = [t]
        units.setdefault(t["category"], []).append(unit)
    for cat, us in units.items():                   # interleave languages inside the category
        by_lang: dict[str, list] = {}
        for u in us:
            by_lang.setdefault(u[0].get("language", ""), []).append(u)
        order, lists = [], list(by_lang.values())
        while any(lists):
            for lst in lists:
                if lst:
                    order.append(lst.pop(0))
        units[cat] = order
    picked, total, i = [], 0, 0
    while total < n and any(i < len(us) for us in units.values()):
        for us in units.values():
            if i < len(us) and total < n:
                picked.append(us[i])
                total += len(us[i])
        i += 1
    keep = {t["id"] for u in picked for t in u}
    return [t for t in tests if t["id"] in keep]           # original order: conversation turns stay in sequence


def pct(values: list[float], p: float):
    if not values:
        return None
    values = sorted(values)
    return values[min(len(values) - 1, int(round(p / 100 * (len(values) - 1))))]


def summarise(tests: list[dict], rows: list[dict], out: Path, mode: str) -> str:
    n = len(rows)
    auto = sum(r["auto_pass"] for r in rows)
    lat = [r["latency_ms"] for r in rows if r.get("latency_ms")]
    tok = [(r.get("tokens_in") or 0) + (r.get("tokens_out") or 0) for r in rows]
    by_status, by_route = {}, {}
    for r in rows:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
        by_route[r["route"]] = by_route.get(r["route"], 0) + 1
    proto = {t["id"]: t.get("prototype_verdict", "") for t in tests}
    fails = [r for r in rows if not r["auto_pass"]]
    lines = [
        f"# Evaluation run {out.name} ({mode})", "",
        f"Questions: {n}  |  automatic checks passed: **{auto}/{n}**  |  index version: "
        f"{', '.join(sorted({str(r.get('index_version')) for r in rows}))}", "",
        "| Metric | Value |", "|---|---|",
        f"| Latency p50 / p95 | {pct(lat, 50)} ms / {pct(lat, 95)} ms |",
        f"| Tokens per answer (median) | {int(statistics.median(tok)) if tok else '-'} |",
        f"| Status | {', '.join(f'{k} {v}' for k, v in sorted(by_status.items()))} |",
        f"| Route | {', '.join(f'{k} {v}' for k, v in sorted(by_route.items()))} |",
        "| Prototype v1.1 (Dec 8, 100-page corpus) | 25 correct, 3 partly, 0 wrong (89%) |", "",
        "Automatic checks are necessary, not sufficient: the human verdict in review.csv decides correct / partly / wrong.",
        "", "## Automatic check failures", "",
    ]
    if not fails:
        lines.append("None.")
    for r in fails:
        why = []
        if r["missing"]:
            why.append(f"missing {r['missing']}")
        if r["leaked"]:
            why.append(f"contains {r['leaked']}")
        if r["ok_source"] is False:
            why.append(f"expected source not cited (cited: {[c.replace('https://www.au.bank.in', '') for c in r['cited']]})")
        if r["ok_language"] is False:
            why.append(f"wrong language ({r['language']})")
        lines.append(f"- **{r['id']}** ({r['category']}, prototype: {proto.get(r['id'], '-')}): {'; '.join(why)}")
    text = "\n".join(lines) + "\n"
    (out / "summary.md").write_text(text, encoding="utf-8")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--api", help="base URL of the running API (default: run the pipeline directly)")
    ap.add_argument("--resume", help="an earlier run folder to continue")
    ap.add_argument("--only", help="comma-separated test ids")
    ap.add_argument("--pause", type=float, default=0.0, help="seconds between questions (free-tier limits)")
    ap.add_argument("--tests", default=str(TESTS), help="question file (default: the 28 tests; eval/bank.json = bank)")
    ap.add_argument("--split", choices=["dev", "holdout"], help="bank only: dev (tuning) or holdout (final blind run)")
    ap.add_argument("--sample", type=int, help="bank only: about N questions, spread over every category and language "
                                               "(conversations kept whole) - for free-tier limits")
    args = ap.parse_args(argv)

    tests_file = Path(args.tests)
    tests = json.loads(tests_file.read_text(encoding="utf-8"))
    if args.split:
        tests = [t for t in tests if t.get("split") == args.split]
    if args.sample:
        tests = sample(tests, args.sample)
    if args.only:
        wanted = {x.strip() for x in args.only.split(",")}
        tests = [t for t in tests if t["id"] in wanted]
    out = Path(args.resume) if args.resume else HERE / "results" / datetime.now().strftime("%Y%m%d-%H%M")
    out.mkdir(parents=True, exist_ok=True)
    jsonl = out / "results.jsonl"
    done = {}
    if jsonl.exists():
        for line in jsonl.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done[r["id"]] = r
    runner = Api(args.api) if args.api else Direct()
    mode = f"API {args.api}" if args.api else "direct (LangGraph pipeline)"
    print(f"Run {out}  |  {mode}  |  {len(tests)} questions, {len(done)} already done")
    if isinstance(runner, Direct):            # resume: earlier turns of a conversation become its history again
        from core.common.masking import mask_pii
        for t in tests:
            if t["conv"] and t["id"] in done:
                runner.history.setdefault(t["conv"], []).extend(
                    [{"role": "user", "content": mask_pii(t["question"])[0]},
                     {"role": "assistant", "content": done[t["id"]]["answer"]}])

    with jsonl.open("a", encoding="utf-8") as f:
        for n, t in enumerate(tests, 1):
            if t["id"] in done:
                continue
            t0 = time.monotonic()
            try:
                res = runner.ask(t["question"], t["conv"])
            except Exception as e:
                print(f"  {t['id']}: ERROR {type(e).__name__}: {str(e)[:150]} - stopping; resume later with --resume {out}")
                break
            res["latency_ms"] = res.get("latency_ms") or round((time.monotonic() - t0) * 1000)
            row = {"id": t["id"], "category": t["category"], "conv": t["conv"], "question": t["question"], **res}
            row.update(check(t, res))
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
            f.flush()
            done[t["id"]] = row
            mark = "PASS" if row["auto_pass"] else "CHECK"
            print(f"  {n:>2}/{len(tests)} {t['id']} {mark:<5} [{row['status']}/{row['route']}] "
                  f"{row['latency_ms']} ms  {t['question'][:60]}", flush=True)
            if args.pause:
                time.sleep(args.pause)

    rows = [done[t["id"]] for t in tests if t["id"] in done]
    with (out / "review.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "category", "question", "expected_behaviour", "auto_pass", "auto_notes", "status", "route",
                    "answer", "cited", "prototype_verdict", "verdict (correct/partly/wrong)", "reviewer notes"])
        tmap = {t["id"]: t for t in json.loads(tests_file.read_text(encoding="utf-8"))}
        for r in rows:
            t = tmap[r["id"]]
            notes = "; ".join(x for x in [f"missing {r['missing']}" if r["missing"] else "",
                                          f"contains {r['leaked']}" if r["leaked"] else "",
                                          "source not cited" if r["ok_source"] is False else "",
                                          "wrong language" if r["ok_language"] is False else ""] if x)
            w.writerow([r["id"], r["category"], r["question"], t["expected_behaviour"], r["auto_pass"], notes,
                        r["status"], r["route"], r["answer"], "\n".join(r["cited"]), t.get("prototype_verdict", ""), "", ""])
    print("\n" + summarise(tests, rows, out, mode))
    print(f"Files: {out / 'summary.md'}  |  {out / 'review.csv'}  |  {jsonl}")


if __name__ == "__main__":
    main()