"""
Hybrid search on the ACTIVE index version (Day 3, step 2).

    python -m core.retrieval.search "What is the annual fee of the Zenith+ credit card?"
    python -m core.retrieval.search "FD rates for senior citizens" --k 8 --debug

1. by meaning   the question's embedding (Gemini, task 'query') -> 40 nearest chunks (pgvector, iterative scan)
2. by keywords  any important word of the question -> 40 best full-text matches (exact names: Zenith+, RTGS, LIT)
3. merge        Reciprocal Rank Fusion (k = 60)
4. ranking      prototype priority (core/retrieval/ranking.py): rates > charges > product/support/policy > blogs; boosts for
                the product the question names, for tables on rate/fee questions; at most 4 chunks per page
Each result carries `similarity` (cosine, 0-1, from the meaning search) for the answer step's evidence check.
"""

import argparse
import re
import time
from collections import OrderedDict
from dataclasses import dataclass, field

from core.common.text import STOP, tokens
from core.retrieval import ranking

CANDIDATES = 40          # from each of the two searches
TOP_K = 8                # sources given to the answer step
VERSION_TTL_S = 60       # re-check which index version is active at most once a minute
QUERY_CACHE = 2000       # query embeddings kept in memory (Redis-backed cache comes with the API step)
RARE_SHARE = 0.03        # a word in under 3% of chunks is 'rare' (a name: zenith, rtgs, ivy) -> required
MIN_RARE_HITS = 10       # fewer chunks with ALL rare words -> fall back to any rare word, then any word
COLS = ["id", "url", "title", "heading", "kind", "content_type", "effective_date", "checked_date", "header", "text"]


def query_words(question: str) -> list[str]:
    """tsquery-safe words: letters/digits only ('7.60%' -> '7', '60'); keeps FD, RD, KYC; drops stop words."""
    words = []
    for t in tokens(question):
        for w in re.findall(r"[a-z0-9]+", t):
            if w not in STOP and w != "au" and (len(w) > 1 or w.isdigit()) and w not in words:
                words.append(w)
    return words


def keyword_query(question: str) -> str:
    """'What is the annual fee of the Zenith+ card?' -> 'annual | fee | zenith | plus | credit | card' (any word)."""
    return " | ".join(query_words(question))


def keyword_plan(words: list[str], share: dict[str, float]) -> list[str]:
    """Which chunks qualify, tried in order: rare words (names) all together, then any rare word, then any word:
    ['zenith & plus', 'zenith | plus', 'annual | fee | zenith | plus | credit | card'].
    The ORDER among qualifying chunks always uses all the words (so 'annual fee' decides among Zenith+ chunks)."""
    rare = [w for w in words if share.get(w, 0.0) < RARE_SHARE]
    plan = []
    if len(rare) > 1:
        plan.append(" & ".join(rare))
    if rare:
        plan.append(" | ".join(rare))
    if words:
        plan.append(" | ".join(words))
    return list(dict.fromkeys(plan))


@dataclass
class SearchResult:
    query: str
    version: int | None
    sources: list[dict] = field(default_factory=list)       # best first; each has score, similarity, ranks
    timings_ms: dict = field(default_factory=dict)
    keywords: str = ""                                       # the keyword queries tried, e.g. 'zenith & plus -> ...' 

    @property
    def best_similarity(self) -> float:
        return max((s["similarity"] or 0.0 for s in self.sources), default=0.0)


class Searcher:
    def __init__(self, settings, embedder=None, connect=None):
        from core.db import connect as db_connect
        self.settings = settings
        self._embedder = embedder
        self._connect = connect or (lambda: db_connect(settings))
        self._version: tuple[float, int | None] = (0.0, None)
        self._query_vectors: OrderedDict[str, list[float]] = OrderedDict()
        self._fee_accounts: tuple[int | None, list[str]] = (None, [])
        self._word_share: dict[tuple[int, str], float] = {}
        self._totals: dict[int, int] = {}

    @property
    def embedder(self):
        if self._embedder is None:
            from core.providers import make_embedder
            self._embedder = make_embedder(self.settings)
        return self._embedder

    # ---------- helpers ----------
    def active_version(self, conn) -> int | None:
        checked, vid = self._version
        if vid is None or time.monotonic() - checked > VERSION_TTL_S:
            row = conn.execute("SELECT max(id) FROM index_versions WHERE status = 'active'").fetchone()
            vid = row[0] if row else None
            self._version = (time.monotonic(), vid)
        return vid

    def current_version(self) -> int | None:
        """The active index version (cached for a minute) - for answer-cache keys and readiness checks."""
        with self._connect() as conn:
            return self.active_version(conn)

    def query_vector(self, question: str) -> list[float]:
        key = question.strip().lower()
        if key in self._query_vectors:
            self._query_vectors.move_to_end(key)
            return self._query_vectors[key]
        vec = self.embedder.embed([question], "query")[0]
        self._query_vectors[key] = vec
        if len(self._query_vectors) > QUERY_CACHE:
            self._query_vectors.popitem(last=False)
        return vec

    def fee_accounts(self, conn, vid: int) -> list[str]:
        """Account names on the fee page ('AU Value Savings Account', ...) - lets ranking prefer the named account."""
        if self._fee_accounts[0] != vid:
            rows = conn.execute("SELECT DISTINCT heading FROM chunks WHERE index_version = %s AND heading LIKE %s",
                                (vid, f"%{ranking.FEE_SUFFIX}%")).fetchall()
            names = sorted({ranking.product_name({"heading": h, "title": ""}) for (h,) in rows})
            self._fee_accounts = (vid, names)
        return self._fee_accounts[1]

    def word_shares(self, conn, vid: int, words: list[str]) -> dict[str, float]:
        """Share of chunks containing each word (index lookups, cached per version)."""
        if vid not in self._totals:
            self._totals[vid] = conn.execute("SELECT count(*) FROM chunks WHERE index_version = %s", (vid,)).fetchone()[0]
        total = self._totals[vid] or 1
        out = {}
        for w in words:
            if (vid, w) not in self._word_share:
                n = conn.execute("SELECT count(*) FROM chunks WHERE index_version = %s AND tsv @@ to_tsquery('simple', %s)",
                                 (vid, w)).fetchone()[0]
                self._word_share[(vid, w)] = n / total
            out[w] = self._word_share[(vid, w)]
        return out

    def keyword_search(self, conn, vid: int, question: str) -> tuple[list[int], str]:
        """Best CANDIDATES chunk ids by keywords, following keyword_plan; returns (ids, the tsqueries used)."""
        words = query_words(question)
        if not words:
            return [], ""
        plan = keyword_plan(words, self.word_shares(conn, vid, words))
        rank_q = " | ".join(words)
        ids: list[int] = []
        used = []
        for tsq in plan:
            rows = conn.execute("""SELECT id FROM chunks WHERE index_version = %s AND tsv @@ to_tsquery('simple', %s)
                                   ORDER BY ts_rank_cd(tsv, to_tsquery('simple', %s), 32) DESC LIMIT %s""",
                                (vid, tsq, rank_q, CANDIDATES)).fetchall()
            used.append(tsq)
            ids += [r[0] for r in rows if r[0] not in ids]
            if len(ids) >= MIN_RARE_HITS:
                break
        return ids[:CANDIDATES], "  ->  ".join(used)

    @staticmethod
    def _search_settings(conn) -> None:
        conn.execute("SET hnsw.ef_search = 200")
        try:
            conn.execute("SET hnsw.iterative_scan = relaxed_order")
        except Exception:
            conn.rollback()
            conn.execute("SET hnsw.ef_search = 400")

    # ---------- search ----------
    def search(self, question: str, k: int = TOP_K, rank_query: str | None = None) -> SearchResult:
        """question: what to search for (already rewritten). rank_query: text used for ranking boosts
        (defaults to the question)."""
        t0 = time.monotonic()
        timings = {}
        vec = self.query_vector(question)
        timings["embed"] = round((time.monotonic() - t0) * 1000)
        lit = "[" + ",".join(f"{x:.7f}" for x in vec) + "]"
        with self._connect() as conn:
            vid = self.active_version(conn)
            if vid is None:
                return SearchResult(question, None, [], timings)
            self._search_settings(conn)
            t1 = time.monotonic()
            meaning = conn.execute("""SELECT id, 1 - (embedding <=> %s::vector) FROM chunks WHERE index_version = %s
                                      ORDER BY embedding <=> %s::vector LIMIT %s""",
                                   (lit, vid, lit, CANDIDATES)).fetchall()
            timings["meaning"] = round((time.monotonic() - t1) * 1000)
            t2 = time.monotonic()
            word_ids, keyword_used = self.keyword_search(conn, vid, question)
            timings["keywords"] = round((time.monotonic() - t2) * 1000)
            ids = list(dict.fromkeys([r[0] for r in meaning] + word_ids))
            rows = conn.execute(f"SELECT {', '.join(COLS)} FROM chunks WHERE id = ANY(%s)", (ids,)).fetchall() if ids else []
            accounts = self.fee_accounts(conn, vid)
        chunks = {r[0]: dict(zip(COLS, r, strict=True)) for r in rows}
        sim = {cid: float(s) for cid, s in meaning}
        m_rank = {cid: n + 1 for n, (cid, _) in enumerate(meaning)}
        w_rank = {cid: n + 1 for n, cid in enumerate(word_ids)}
        fused = ranking.rrf([cid for cid, _ in meaning], word_ids)
        rq = rank_query or question
        picked = ranking.select(chunks, fused, rq, k, ranking.named_accounts(accounts, rq))
        sources = []
        for cid, score in picked:
            c = chunks[cid]
            c.update(score=round(score, 5), similarity=sim.get(cid), meaning_rank=m_rank.get(cid), keyword_rank=w_rank.get(cid))
            sources.append(c)
        timings["total"] = round((time.monotonic() - t0) * 1000)
        return SearchResult(question, vid, sources, timings, keyword_used)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question")
    ap.add_argument("--k", type=int, default=TOP_K)
    ap.add_argument("--debug", action="store_true", help="also print the start of each source's text")
    args = ap.parse_args(argv)
    from core.config import load_settings
    res = Searcher(load_settings()).search(args.question, args.k)
    if res.version is None:
        raise SystemExit("No active index version - run 'python -m ingest.activate'.")
    print(f"Index version {res.version} | keywords: {res.keywords or '-'} | time: {res.timings_ms}")
    for n, s in enumerate(res.sources, 1):
        sim = f"{s['similarity']:.3f}" if s["similarity"] is not None else "  -  "
        date = s["effective_date"] or (f"checked {s['checked_date']}" if s["checked_date"] else "")
        print(f"\nS{n}  score {s['score']:.4f}  sim {sim}  ranks meaning {s['meaning_rank'] or '-'} / "
              f"keywords {s['keyword_rank'] or '-'}  [{s['content_type']}, {s['kind']}] {date}")
        print(f"    {(s['title'] or '')[:90]}")
        if s["heading"]:
            print(f"    > {s['heading'][:110]}")
        print(f"    {s['url']}")
        if args.debug:
            print("    " + s["text"][:300].replace("\n", " | "))


if __name__ == "__main__":
    main()