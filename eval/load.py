"""
Load test (Dec 19, Day 7): how many people can use the assistant at once, measured on OUR system - API, sessions,
cache, the real search over pgvector, the database - with the model and the embeddings replaced by stubs that wait
like the real services (core/providers/stub.py). Groq / Gemini quotas are not touched and nothing is paid for.

    python -m eval.load                                  starts its own server (port 8099) with the stubs, runs
                                                         10 -> 50 -> 100 -> 200 users, 45 s each, then stops it
    python -m eval.load --levels 10,50 --duration 20     shorter
    python -m eval.load --url http://localhost:8000      an already-running server (must be started with
                                                         LLM_PROVIDER=stub EMBED_PROVIDER=stub, or it spends quota)

Each virtual user keeps one conversation (session_id), asks a question from eval/bank.json, waits for the answer,
"reads" for 1-3 s and asks the next. Results: eval/results/load/load_<time>.md and .json (p50/p95/p99, throughput,
errors, cache hits per level).
"""

import argparse
import asyncio
import json
import os
import random
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "eval" / "results" / "load"
SLO_P95_MS = 5000                  # target: 95% of answers within 5 s
SLO_ERRORS = 0.01                  # and under 1% errors


def questions(path: Path = ROOT / "eval" / "bank.json") -> list[str]:
    """Single questions only (follow-ups need their earlier turns)."""
    try:
        bank = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ["What is the FD interest rate for senior citizens?", "Savings account minimum balance?"]
    return [b["question"] for b in bank if b.get("question") and not b.get("conv")] or ["FD rates?"]


def pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


async def user(client: httpx.AsyncClient, qs: list[str], until: float, rows: list, think: tuple[float, float],
               rnd: random.Random) -> None:
    sid = None
    while time.monotonic() < until:
        body = {"message": rnd.choice(qs), "channel": "api"}
        if sid:
            body["session_id"] = sid
        t0 = time.perf_counter()
        try:
            r = await client.post("/v1/chat", json=body)
            ms = (time.perf_counter() - t0) * 1000
            if r.status_code == 200:
                d = r.json()
                sid = d.get("session_id") or sid
                rows.append({"ms": ms, "code": 200, "status": d.get("status"), "cached": bool(d.get("cached"))})
            else:
                rows.append({"ms": ms, "code": r.status_code, "status": "http_error", "cached": False})
        except httpx.HTTPError as e:
            rows.append({"ms": (time.perf_counter() - t0) * 1000, "code": 0, "status": type(e).__name__,
                         "cached": False})
        await asyncio.sleep(rnd.uniform(*think))


def summarise(users: int, rows: list[dict], seconds: float) -> dict:
    ok = [r for r in rows if r["code"] == 200]
    fresh = [r["ms"] for r in ok if not r["cached"]]
    errors = len(rows) - len(ok)
    statuses: dict[str, int] = {}
    for r in rows:
        statuses[r["status"] or "?"] = statuses.get(r["status"] or "?", 0) + 1
    all_ms = [r["ms"] for r in ok]
    res = {
        "users": users, "requests": len(rows), "ok": len(ok), "errors": errors,
        "error_rate": round(errors / len(rows), 4) if rows else 0.0,
        "throughput_rps": round(len(ok) / seconds, 2) if seconds else 0.0,
        "p50_ms": round(pct(all_ms, 50)), "p95_ms": round(pct(all_ms, 95)), "p99_ms": round(pct(all_ms, 99)),
        "max_ms": round(max(all_ms)) if all_ms else 0,
        "fresh_p95_ms": round(pct(fresh, 95)), "mean_ms": round(statistics.fmean(all_ms)) if all_ms else 0,
        "cache_hits": sum(r["cached"] for r in ok), "statuses": statuses,
    }
    res["meets_target"] = bool(rows) and res["p95_ms"] <= SLO_P95_MS and res["error_rate"] <= SLO_ERRORS
    return res


async def level(url: str, users: int, duration: float, qs: list[str], think: tuple[float, float],
                timeout: float, seed: int) -> dict:
    rows: list[dict] = []
    limits = httpx.Limits(max_connections=users + 10, max_keepalive_connections=users + 10)
    async with httpx.AsyncClient(base_url=url, timeout=timeout, limits=limits) as client:
        start = time.monotonic()
        until = start + duration
        tasks = []
        for i in range(users):                       # ramp up over the first 20% of the level, not all at once
            tasks.append(asyncio.create_task(user(client, qs, until, rows, think, random.Random(seed + i))))
            await asyncio.sleep(duration * 0.2 / users)
        await asyncio.gather(*tasks)
        return summarise(users, rows, time.monotonic() - start)


def start_server(port: int, env_extra: dict | None = None) -> subprocess.Popen:
    env = dict(os.environ, LLM_PROVIDER="stub", EMBED_PROVIDER="stub", STT_PROVIDER="off", REFRESH_DAILY_AT="",
               LOG_LEVEL="WARNING", **(env_extra or {}))
    if env.get("APP_ENV") == "prod":
        env["APP_ENV"] = "dev"
    return subprocess.Popen([sys.executable, "-m", "uvicorn", "api.app:app", "--port", str(port), "--log-level",
                             "warning"], cwd=ROOT, env=env)


def wait_ready(url: str, proc: subprocess.Popen | None, seconds: float = 60) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if proc is not None and proc.poll() is not None:
            raise SystemExit(f"server stopped (exit {proc.returncode}) - is the database (docker au-db) running?")
        try:
            if httpx.get(url + "/health", timeout=2).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(1)
    raise SystemExit(f"server at {url} not ready after {seconds:.0f} s")


def check_stub(url: str) -> None:
    """Refuse to load-test a server that would call the real model (quota) - one probe question."""
    r = httpx.post(url + "/v1/chat", json={"message": "What is the FD interest rate?", "channel": "api"}, timeout=60)
    if r.status_code != 200:
        raise SystemExit(f"probe question failed: HTTP {r.status_code} {r.text[:200]}")
    if "load-test answer" not in r.json().get("answer", "") and r.json().get("status") == "answered":
        raise SystemExit("this server answers with the REAL model - start it with LLM_PROVIDER=stub EMBED_PROVIDER=stub")


def report(results: list[dict], meta: dict) -> str:
    lines = [f"# Load test - {meta['when']}", "",
             f"Model and embeddings: **stubs** (LLM ~{meta['stub_llm_ms']} ms, embeddings ~{meta['stub_embed_ms']} ms, "
             f"like the real providers' median). Everything else is real: API, sessions, answer cache, keyword + "
             f"vector search on the pgvector index, conversation storage.", "",
             f"Each user: one conversation, a question from eval/bank.json, then {meta['think'][0]:g}-{meta['think'][1]:g} s "
             f"reading time. {meta['duration']:g} s per level. Target: p95 <= {SLO_P95_MS / 1000:g} s and errors "
             f"<= {SLO_ERRORS:.0%}.", "",
             "| Users | Requests | Answers/s | p50 | p95 | p99 | Errors | Cache hits | Target |",
             "|---:|---:|---:|---:|---:|---:|---:|---:|:---:|"]
    for r in results:
        lines.append(f"| {r['users']} | {r['requests']} | {r['throughput_rps']} | {r['p50_ms']} ms | {r['p95_ms']} ms | "
                     f"{r['p99_ms']} ms | {r['error_rate']:.1%} | {r['cache_hits']} | "
                     f"{'yes' if r['meets_target'] else '**no**'} |")
    passing = [r["users"] for r in results if r["meets_target"]]
    lines += ["", f"**Highest level within target: {max(passing) if passing else 'none'} users at once.**", "",
              "Statuses per level: " + "; ".join(
                  f"{r['users']}: " + ", ".join(f"{k} {v}" for k, v in sorted(r["statuses"].items())) for r in results),
              "", "Not measured here: the real model's own limits (Groq free tier: ~8K tokens/min per key, so in "
              "practice ~1-2 answers/min per key) - production uses a paid/provisioned model (e.g. Bedrock), whose "
              "throughput is set by its quota, not by this system."]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", help="an already-running server (started with the stubs)")
    ap.add_argument("--port", type=int, default=8099)
    ap.add_argument("--levels", default="10,50,100,200")
    ap.add_argument("--duration", type=float, default=45)
    ap.add_argument("--think", default="1,3", help="seconds between a user's questions: min,max")
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    levels = [int(x) for x in a.levels.split(",") if x.strip()]
    think = tuple(float(x) for x in a.think.split(","))[:2]
    proc = None
    url = (a.url or f"http://127.0.0.1:{a.port}").rstrip("/")
    try:
        if not a.url:
            print(f"starting the API with stub model/embeddings on port {a.port} ...", flush=True)
            proc = start_server(a.port)
        wait_ready(url, proc)
        check_stub(url)
        qs = questions()
        results = []
        for n in levels:
            print(f"{n} users for {a.duration:g} s ...", flush=True)
            r = asyncio.run(level(url, n, a.duration, qs, think, a.timeout, seed=n))
            results.append(r)
            print(f"   {r['throughput_rps']} answers/s   p50 {r['p50_ms']} ms   p95 {r['p95_ms']} ms   "
                  f"errors {r['error_rate']:.1%}   {'OK' if r['meets_target'] else 'ABOVE TARGET'}", flush=True)
        meta = {"when": datetime.now().strftime("%Y-%m-%d %H:%M"), "duration": a.duration, "think": think,
                "stub_llm_ms": os.environ.get("STUB_LLM_MS", "900"), "stub_embed_ms": os.environ.get("STUB_EMBED_MS", "120")}
        a.out.mkdir(parents=True, exist_ok=True)
        stem = a.out / f"load_{datetime.now().strftime('%Y%m%d-%H%M')}"
        stem.with_suffix(".json").write_text(json.dumps({"meta": meta, "levels": results}, indent=2), encoding="utf-8")
        md = report(results, meta)
        stem.with_suffix(".md").write_text(md, encoding="utf-8")
        print("\n" + md + f"\nsaved {stem}.md")
        return 0
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    sys.exit(main())