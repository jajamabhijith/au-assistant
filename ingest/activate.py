"""
Day 2, step 7 - check an index version and make it the one the assistant searches. Only one version is 'active';
the previous one is kept as 'retired' so it can be switched back instantly.

    python -m ingest.activate --check      # run the checks only
    python -m ingest.activate              # check, then activate the newest 'ready' version
    python -m ingest.activate --rollback   # switch back to the previous version
    python -m ingest.activate --cleanup    # delete old versions (keeps the active one and one to roll back to)

Checks (all must pass, or nothing changes):
  1. complete    every chunk has a vector of the right size
  2. size        not far smaller than the active version (a broken crawl must not replace a good index)
  3. searches    a few real questions find the right page in the top 5 (by meaning or by keywords)
"""

import argparse
import re
import time

from core.config import load_settings
from core.common.text import STOP

MIN_SHARE_OF_ACTIVE = 0.8      # a new version may not have fewer than 80% of the active version's chunks
MIN_SEARCH_PASS = 0.8          # share of smoke questions that must find their page
TOP = 5

# (question, any of these words must appear in a top-5 result's URL or title)
SMOKE = [
    ("What is the annual fee of the Zenith+ credit card?", ["zenith"]),
    ("RTGS and NEFT timings", ["rtgs", "neft"]),
    ("Fixed deposit interest rates for senior citizens", ["fixed-deposit", "interest-rate", "fd"]),
    ("Savings account minimum balance charges", ["service-fee", "savings"]),
    ("How do I get a safe deposit locker?", ["locker"]),
    ("Where can I download the account closure form?", ["closure"]),
    ("Which airport lounges can I use with my card?", ["lounge"]),
    ("How to report an unauthorised transaction?", ["unauthorised", "unauthorized", "fraud", "report"]),
    ("Home loan eligibility", ["home-loan", "home loan"]),
    ("Nomination facility for bank accounts", ["nomination", "nominee"]),
]


def any_word_query(question: str) -> str:
    """'Where can I download the account closure form?' -> 'download | account | closure | form' (like real search:
    any important word, ranked by how many match - not every word in one chunk)."""
    words = [w for w in re.findall(r"[a-z0-9]+", question.lower()) if w not in STOP and len(w) > 2]
    return " | ".join(dict.fromkeys(words)) or "none"


def search_settings(conn) -> None:
    """Vector search with a filter (one index version) must not stop short: pgvector 0.8+ 'iterative scan' keeps
    scanning until enough rows of that version are found. Older pgvector: a larger candidate list instead."""
    conn.execute("SET hnsw.ef_search = 200")
    try:
        conn.execute("SET hnsw.iterative_scan = relaxed_order")
    except Exception:
        conn.rollback()
        conn.execute("SET hnsw.ef_search = 400")


def cleanup(conn) -> list[int]:
    """Delete versions that will never be used: everything except the active one, the newest retired one (rollback)
    and anything newer than the active one (still being built / waiting for activation)."""
    active = conn.execute("SELECT max(id) FROM index_versions WHERE status = 'active'").fetchone()[0]
    if active is None:
        return []
    keep_retired = conn.execute("SELECT max(id) FROM index_versions WHERE status = 'retired'").fetchone()[0]
    gone = conn.execute("""DELETE FROM index_versions WHERE id < %s AND status <> 'active' AND id IS DISTINCT FROM %s
                           RETURNING id""", (active, keep_retired)).fetchall()
    conn.commit()
    return sorted(r[0] for r in gone)


def found(results: list[tuple[str, str]], words: list[str]) -> bool:
    """results: [(url, title)] - does any of them contain one of the expected words?"""
    text = " ".join(f"{u} {t}".lower() for u, t in results)
    return any(w in text for w in words)


def check_version(conn, vid: int, dim: int, embedder) -> list[tuple[str, bool, str]]:
    out = []
    total, missing, wrong = conn.execute(
        "SELECT count(*), count(*) FILTER (WHERE embedding IS NULL), "
        "count(*) FILTER (WHERE embedding IS NOT NULL AND vector_dims(embedding) <> %s) FROM chunks WHERE index_version = %s",
        (dim, vid)).fetchone()
    out.append(("complete", total > 0 and missing == 0 and wrong == 0,
                f"{total} chunks, {missing} without a vector, {wrong} with the wrong size"))

    active = conn.execute("SELECT id, chunks FROM index_versions WHERE status = 'active' ORDER BY id DESC LIMIT 1").fetchone()
    if active and active[0] != vid:
        ok = total >= MIN_SHARE_OF_ACTIVE * (active[1] or 0)
        out.append(("size", ok, f"{total} chunks vs {active[1]} in active version {active[0]} (min {MIN_SHARE_OF_ACTIVE:.0%})"))
    else:
        out.append(("size", True, "first version - nothing to compare with"))

    search_settings(conn)
    passed, lines = 0, []
    for question, words in SMOKE:
        vec = "[" + ",".join(f"{x:.7f}" for x in embedder.embed([question], "query")[0]) + "]"
        by_meaning = conn.execute("""SELECT url, coalesce(title, '') FROM chunks WHERE index_version = %s
                                     ORDER BY embedding <=> %s::vector LIMIT %s""", (vid, vec, TOP)).fetchall()
        tsq = any_word_query(question)
        by_words = conn.execute("""SELECT url, coalesce(title, '') FROM chunks
                                   WHERE index_version = %s AND tsv @@ to_tsquery('simple', %s)
                                   ORDER BY ts_rank_cd(tsv, to_tsquery('simple', %s)) DESC LIMIT %s""",
                                (vid, tsq, tsq, TOP)).fetchall()
        hit_m, hit_w = found(by_meaning, words), found(by_words, words)
        passed += hit_m or hit_w
        top = by_meaning[0][1][:55] if by_meaning else "-"
        lines.append(f"    {'PASS' if hit_m or hit_w else 'FAIL'}  meaning {'Y' if hit_m else '-'}  "
                     f"keywords {'Y' if hit_w else '-'}  {question[:50]:<50}  top: {top}")
    share = passed / len(SMOKE)
    out.append(("searches", share >= MIN_SEARCH_PASS, f"{passed}/{len(SMOKE)} questions found their page\n" + "\n".join(lines)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="only run the checks")
    ap.add_argument("--version", type=int, help="version to check/activate (default: newest 'ready')")
    ap.add_argument("--rollback", action="store_true", help="re-activate the previous (retired) version")
    ap.add_argument("--cleanup", action="store_true", help="delete old versions and their chunks")
    args = ap.parse_args(argv)
    settings = load_settings()
    from core.db import apply_schema, connect
    from core.providers import make_embedder

    with connect(settings) as conn:
        apply_schema(conn)
        if args.cleanup:
            gone = cleanup(conn)
            print(f"Deleted versions: {', '.join(map(str, gone)) or 'none'}")
            return
        if args.rollback:
            cur = conn.execute("SELECT id FROM index_versions WHERE status = 'active'").fetchone()
            prev = conn.execute("SELECT id FROM index_versions WHERE status = 'retired' ORDER BY id DESC LIMIT 1").fetchone()
            if not prev:
                raise SystemExit("No retired version to go back to.")
            if cur:
                conn.execute("UPDATE index_versions SET status = 'ready' WHERE id = %s", (cur[0],))
            conn.execute("UPDATE index_versions SET status = 'active' WHERE id = %s", (prev[0],))
            conn.commit()
            print(f"Rolled back: version {prev[0]} is active" + (f" (version {cur[0]} set back to 'ready')" if cur else ""))
            return

        q = ("SELECT id, embed_model, embed_dim, status FROM index_versions WHERE id = %s" if args.version else
             "SELECT id, embed_model, embed_dim, status FROM index_versions WHERE status = 'ready' ORDER BY id DESC LIMIT 1")
        v = conn.execute(q, (args.version,) if args.version else ()).fetchone()
        if not v:
            raise SystemExit("No 'ready' index version - finish 'python -m ingest.embed' first.")
        vid, model, dim, status = v
        embedder = make_embedder(settings)
        if (model, dim) != (embedder.model_id, embedder.dim):
            raise SystemExit(f"Version {vid} uses {model}/{dim} but settings say {embedder.model_id}/{embedder.dim}.")
        t0 = time.monotonic()
        print(f"Checking index version {vid} (status '{status}', {model}, {dim} dims)")
        results = check_version(conn, vid, dim, embedder)
        for name, ok, detail in results:
            print(f"  [{'OK' if ok else 'FAIL'}] {name}: {detail}")
        all_ok = all(ok for _, ok, _ in results)
        print(f"  ({time.monotonic() - t0:.0f}s)")
        if args.check:
            print("\nChecks only - nothing changed." if all_ok else "\nSome checks failed - this version would NOT be activated.")
            return
        if not all_ok:
            raise SystemExit("\nNot activated: fix the failing check (the current active version stays in use).")
        old = conn.execute("UPDATE index_versions SET status = 'retired' WHERE status = 'active' AND id <> %s RETURNING id",
                           (vid,)).fetchall()
        conn.execute("UPDATE index_versions SET status = 'active' WHERE id = %s", (vid,))
        conn.commit()
        gone = cleanup(conn)
        print(f"\nIndex version {vid} is ACTIVE" + (f"; version {old[0][0]} retired (rollback: --rollback)" if old else "")
              + ". The assistant now searches it." + (f" Deleted old versions: {', '.join(map(str, gone))}." if gone else ""))


if __name__ == "__main__":
    main()