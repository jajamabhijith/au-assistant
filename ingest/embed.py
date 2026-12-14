"""
Day 2, step 6 - embeddings for the index version being built, with the cache and live measurement of the
free-tier limits.

    python -m ingest.embed --limit 200      # trial: embed 200 chunks, print speed and limits
    python -m ingest.embed                  # all remaining chunks; safe to stop (Ctrl+C) and run again
    python -m ingest.embed --fast           # no pacing between batches (to find the per-minute limit)

- Order: rates, charges, products, support, policies, forms ... blogs and campaigns last.
- Cache first: a chunk whose exact text was embedded before (same model, size, task) gets that vector from
  `embed_cache` - nothing is sent. Re-runs and future index versions only embed new or changed chunks.
- Then batches of 20 through the key pool: a per-minute limit (429) rests that key and moves to the next;
  when every key hits its DAILY limit the run stops cleanly and tells you how far it got. Run again tomorrow
  (or with more keys) - it continues where it stopped.
- When no chunk is left without a vector, the version becomes 'ready' (step 7 checks and activates it).
"""

import argparse
import hashlib
import time

from core.config import load_settings

FETCH = 200          # chunks read from the database at a time (embedded in batches of 20)
# Most useful chunks first, so a run stopped by a limit has embedded what customers ask about most.
PRIORITY = """CASE content_type WHEN 'rates' THEN 0 WHEN 'charges' THEN 1 WHEN 'product' THEN 2 WHEN 'support' THEN 3
              WHEN 'policy' THEN 4 WHEN 'partner product' THEN 5 WHEN 'legacy' THEN 6 WHEN 'campaign' THEN 8
              WHEN 'blog' THEN 9 ELSE 7 END"""
TASK = "passage"


def cache_key(model: str, dim: int, text: str) -> str:
    """Same formula in Python and SQL: md5('<model>|<dim>|passage|<header>\\n\\n<text>')."""
    return hashlib.md5(f"{model}|{dim}|{TASK}|{text}".encode()).hexdigest()


def vector_literal(v: list[float]) -> str:
    return "[" + ",".join(f"{x:.7f}" for x in v) + "]"


def building_version(conn, wanted: int | None):
    if wanted:
        row = conn.execute("SELECT id, embed_model, embed_dim, status FROM index_versions WHERE id = %s", (wanted,))
    else:
        row = conn.execute("SELECT id, embed_model, embed_dim, status FROM index_versions "
                           "WHERE status IN ('building', 'ready') ORDER BY id DESC LIMIT 1")
    return row.fetchone()


def fill_from_cache(conn, vid: int, model: str, dim: int) -> int:
    cur = conn.execute("""UPDATE chunks c SET embedding = e.embedding FROM embed_cache e
                          WHERE c.index_version = %s AND c.embedding IS NULL
                            AND e.key = md5(%s || '|' || %s || '|passage|' || c.header || E'\\n\\n' || c.text)""",
                       (vid, model, str(dim)))
    conn.commit()
    return cur.rowcount


def remaining(conn, vid: int) -> int:
    return conn.execute("SELECT count(*) FROM chunks WHERE index_version = %s AND embedding IS NULL", (vid,)).fetchone()[0]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=0, help="embed at most this many chunks (0 = all)")
    ap.add_argument("--version", type=int, help="index version (default: the newest one being built)")
    ap.add_argument("--fast", action="store_true", help="no pacing between batches")
    args = ap.parse_args(argv)
    settings = load_settings()

    from core.db import apply_schema, connect
    from core.providers import make_embedder
    from core.providers.base import ProviderError, QuotaExhausted

    embedder = make_embedder(settings, pace=not args.fast)
    with connect(settings) as conn:
        apply_schema(conn)
        v = building_version(conn, args.version)
        if not v:
            raise SystemExit("No index version being built - run 'python -m ingest.chunk' first.")
        vid, model, dim, status = v
        if (model, dim) != (embedder.model_id, embedder.dim):
            raise SystemExit(f"Version {vid} was chunked for {model}/{dim}, settings say {embedder.model_id}/{embedder.dim}.")
        total = conn.execute("SELECT count(*) FROM chunks WHERE index_version = %s", (vid,)).fetchone()[0]
        cached = fill_from_cache(conn, vid, model, dim)
        left = remaining(conn, vid)
        print(f"Index version {vid}: {total} chunks; {cached} filled from the cache; {left} to embed "
              f"({len(embedder.pool)} keys, {'no pacing' if args.fast else f'{embedder.pause_s:.0f}s between batches'})")

        done, t0, stop = 0, time.monotonic(), ""
        target = min(left, args.limit) if args.limit else left
        try:
            while done < target:
                rows = conn.execute(f"""SELECT id, header || E'\\n\\n' || text FROM chunks
                                        WHERE index_version = %s AND embedding IS NULL ORDER BY {PRIORITY}, id LIMIT %s""",
                                    (vid, min(FETCH, target - done))).fetchall()
                if not rows:
                    break
                for start in range(0, len(rows), embedder.batch):
                    part = rows[start:start + embedder.batch]
                    if done and embedder.pause_s:
                        time.sleep(embedder.pause_s)       # pacing for the free tier (one batch = 20 texts)
                    vectors = embedder.embed([t for _, t in part], TASK)
                    for (cid, text), vec in zip(part, vectors, strict=True):
                        lit = vector_literal(vec)
                        conn.execute("UPDATE chunks SET embedding = %s::vector WHERE id = %s", (lit, cid))
                        conn.execute("INSERT INTO embed_cache (key, embedding) VALUES (%s, %s::vector) "
                                     "ON CONFLICT (key) DO NOTHING", (cache_key(model, dim, text), lit))
                    conn.commit()                         # every batch is kept, even if the run stops later
                    done += len(part)
                    if done % 200 < embedder.batch or done >= target:
                        mins = (time.monotonic() - t0) / 60
                        print(f"  {done}/{target}  ({done / max(mins, 1e-6):.0f} chunks/min)", flush=True)
        except QuotaExhausted as e:
            stop = ("DAILY limit reached on every key" if e.daily else f"all keys rate-limited ({e.wait_s:.0f}s wait)")
        except ProviderError as e:
            stop = f"provider error: {e}"
        except KeyboardInterrupt:
            stop = "stopped by you (Ctrl+C)"

        mins = (time.monotonic() - t0) / 60
        left = remaining(conn, vid)
        if left == 0:
            conn.execute("UPDATE index_versions SET status = 'ready' WHERE id = %s", (vid,))
            conn.commit()
        print(f"\n{'Stopped: ' + stop if stop else 'Done.'}")
        print(f"Embedded now: {done} in {mins:.1f} min ({done / max(mins, 1e-6):.0f} chunks/min); "
              f"from cache: {cached}; still to embed: {left}")
        print("Keys (measured this run): " + "; ".join(
            f"{k['key']}: {k['calls']} calls, rate-limited {k['rate_limited']}x, {k['state']}" for k in embedder.pool.status()))
        if left:
            if done and stop.startswith("DAILY"):
                print(f"Measured daily capacity: about {done} chunks per day with these keys "
                      f"-> about {left / done:.1f} more day(s) for the rest.")
            print("Run 'python -m ingest.embed' again to continue - finished chunks are kept.")
        else:
            print(f"Index version {vid} is complete -> status 'ready'. Next: python -m ingest.activate")


if __name__ == "__main__":
    main()