"""Why is a page missing from search results? Compares the approximate vector index with an exact check.

    python -m scripts.why_missing "What interest rate does AU Bank give on a 2 year FD right now?" \
        https://www.au.bank.in/interest-rates/fixed-deposit-interest-rates

For each chunk of the page it prints:
  exact sim / exact rank   cosine similarity to the question and its true rank among all chunks (full scan)
  in HNSW top 40           whether the normal (approximate) meaning search returned it
  keyword match / rank     whether the keyword query matches it, and its rank among matching chunks
"""
import argparse
import sys

from core.config import load_settings
from core.db import vector_index, vector_index_state, version_filter
from core.retrieval.search import CANDIDATES, Searcher, keyword_plan, query_words


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question")
    ap.add_argument("url")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    s = Searcher(load_settings())
    vec = s.query_vector(args.question)
    lit = "[" + ",".join(f"{x:.7f}" for x in vec) + "]"
    words = query_words(args.question)

    with s._connect() as conn:
        vid = s.active_version(conn)
        total = conn.execute("SELECT count(*) FROM chunks WHERE index_version = %s", (vid,)).fetchone()[0]
        mine = conn.execute("""SELECT id, kind, left(heading, 70), 1 - (embedding <=> %s::vector)
                               FROM chunks WHERE index_version = %s AND url = %s ORDER BY id""",
                            (lit, vid, args.url)).fetchall()
        if not mine:
            print(f"No chunks for {args.url} in index version {vid}.")
            return

        # exact top 40 (no index: a plain sort over every row)
        conn.execute("SET enable_indexscan = off")
        exact = conn.execute(f"""SELECT id FROM chunks WHERE {version_filter(vid)}
                                ORDER BY embedding <=> %s::vector LIMIT %s""", (lit, CANDIDATES)).fetchall()
        conn.execute("RESET enable_indexscan")
        exact_ids = [r[0] for r in exact]

        # approximate top 40, exactly as the search does it
        s._search_settings(conn)
        hnsw = conn.execute(f"""SELECT id FROM chunks WHERE {version_filter(vid)}
                               ORDER BY embedding <=> %s::vector LIMIT %s""", (lit, CANDIDATES)).fetchall()
        hnsw_ids = [r[0] for r in hnsw]

        # keyword: the ranking query (all words) and the plan's first step
        rank_q = " | ".join(words)
        plan = keyword_plan(words, s.word_shares(conn, vid, words)) if words else []

        print(f"Index version {vid} | {total} chunks | words: {words} | keyword plan: {plan}")
        print(f"Vector index {vector_index(vid)}: {vector_index_state(conn, vid)}")
        print(f"Exact top-40 vs HNSW top-40 overlap: {len(set(exact_ids) & set(hnsw_ids))}/40")
        last = conn.execute("SELECT 1 - (embedding <=> %s::vector) FROM chunks WHERE id = %s",
                            (lit, exact_ids[-1])).fetchone()[0]
        print(f"40th exact similarity: {last:.3f}\n")
        for cid, kind, heading, sim in mine:
            rank = conn.execute("""SELECT count(*) + 1 FROM chunks WHERE index_version = %s
                                   AND 1 - (embedding <=> %s::vector) > %s""", (vid, lit, sim)).fetchone()[0]
            kw = conn.execute("""SELECT tsv @@ to_tsquery('simple', %s), ts_rank_cd(tsv, to_tsquery('simple', %s), 32)
                                 FROM chunks WHERE id = %s""", (rank_q, rank_q, cid)).fetchone() if words else (None, None)
            kw_rank = None
            if kw[0]:
                kw_rank = conn.execute("""SELECT count(*) + 1 FROM chunks WHERE index_version = %s
                                          AND tsv @@ to_tsquery('simple', %s)
                                          AND ts_rank_cd(tsv, to_tsquery('simple', %s), 32) > %s""",
                                       (vid, rank_q, rank_q, kw[1])).fetchone()[0]
            print(f"{cid}  {kind:5}  exact sim {sim:.3f}  exact rank {rank:>5}  "
                  f"in exact top 40: {'yes' if cid in exact_ids else 'no ':3}  in HNSW top 40: {'yes' if cid in hnsw_ids else 'no'}  "
                  f"keyword match: {kw[0]}  rank {kw_rank}")
            print(f"        {heading}")


if __name__ == "__main__":
    main()