"""
Hybrid search on the ACTIVE index version (Day 3, step 2).

    python -m core.retrieval.search "What is the annual fee of the Zenith+ credit card?"
    python -m core.retrieval.search "FD rates for senior citizens" --k 8 --debug

1. by meaning   the question's embedding (Gemini, task 'query') -> 40 nearest chunks (pgvector, iterative scan)
2. by keywords  any important word of the question -> 40 best full-text matches (exact names: Zenith+, RTGS, LIT)
3. rate tables   rate / fee questions only: exact meaning search over just the rates / charges TABLES (a few hundred),
                 so a table of numbers competes with other tables, not with 19,000 chunks of prose (Dec 15)
3. merge        Reciprocal Rank Fusion (k = 60)
4. ranking      prototype priority (core/retrieval/ranking.py): rates > charges > product/support/policy > blogs; boosts for
                the product the question names, for tables on rate/fee questions; at most 4 chunks per page
Each result carries `similarity` (cosine, 0-1, from the meaning search) for the answer step's evidence check.
"""

import argparse
import re
import sys
import time
from collections import OrderedDict
from dataclasses import dataclass, field

from core.common.text import STOP, tokens
from core.db import version_filter
from core.retrieval import fee_matrix, ranking

CANDIDATES = 40          # from each of the two searches
TOP_K = 8                # sources given to the answer step
VERSION_TTL_S = 60       # re-check which index version is active at most once a minute
QUERY_CACHE = 2000       # query embeddings kept in memory (Redis-backed cache comes with the API step)
TABLE_CANDIDATES = 60    # rate tables scored exactly; the plain (non Green/Bulk/FCNR...) ones are kept ...
TABLE_KEEP = 8           # ... up to this many, as a third ranked list,
TABLE_MAX_GAP = 0.08     # the table list counts only if its best table is this close to the best meaning match:
                         # FD 0.682 vs 0.740, savings 0.765 vs 0.765 - but 'Altura vs Vetta fees' 0.565 vs 0.697
                         # (no table answers it; unrelated fee tables pushed out the card pages, Dec 17)
TABLE_MARGIN = 0.05      # ... and only those within this similarity of the best plain table: the asked product's
                         # tables stand out (savings 0.765 vs FD 0.652), so other products' tables stay out (Dec 15)
TOPIC_MAX_WORDS = 3      # typed message this short = a topic search (search-bar style)
RARE_SHARE = 0.03        # a word in under 3% of chunks is 'rare' (a name: zenith, rtgs, ivy) -> required
MIN_RARE_HITS = 10       # fewer chunks with ALL rare words -> fall back to any rare word, then any word
COLS = ["id", "url", "title", "heading", "kind", "content_type", "effective_date", "checked_date", "header", "text"]


# Question filler: words that say HOW someone asks, not WHAT about. They are uncommon in bank pages, so without
# this list they count as 'rare' and wrongly decide which chunks qualify ('...does AU Bank give on a 2 year FD').
# Query side only - the index is unchanged. Not here on purpose: 'current' (current account), 'offer' (card offers).
QUERY_FILLER = set("""give gives given giving provide provides provided providing right now currently today
latest nowadays presently know want need like let could would should kindly am us we they
them their there have has had any much many also just please hi hello hey sir madam
hai hain kya ka ki ke ko se mujhe batao bataiye bataye chahiye""".split())


# Short forms people type -> the words the pages use ('FD' questions must match 'Fixed Deposit' headers).
# Added next to the short form, which is kept. Query side only.
ABBREVIATIONS = {"fd": ("fixed", "deposit"), "fds": ("fixed", "deposit"), "rd": ("recurring", "deposit"),
                 "rds": ("recurring", "deposit"), "byaj": ("interest",), "byaaj": ("interest",),
                 "nri": ("nre", "nro")}


def query_words(question: str) -> list[str]:
    """tsquery-safe words: letters/digits only ('7.60%' -> '7', '60'); keeps FD, RD, KYC; drops stop words
    and question filler ('give', 'right now', 'batao')."""
    words = []
    for t in tokens(question):
        for w in re.findall(r"[a-z0-9]+", t):
            if w in QUERY_FILLER:
                continue
            if w not in STOP and w != "au" and (len(w) > 1 or w.isdigit()) and w not in words:
                words.append(w)
    for w in list(words):
        for extra in ABBREVIATIONS.get(w, ()):
            if extra not in words:
                words.append(extra)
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


CARD_PRODUCT = re.compile(r"\bcredit\s+cards?\b|\bloans?\b|\bemi\b|\blocker\b|\bforex\b", re.I)
COMPARE = re.compile(r"\b(compare|comparison|vs\.?|versus|difference|differ|differs|better|fark|farak|antar)\b|अंतर|तुलना|फ़र्क|फर्क",
                     re.I)
JOINER = re.compile(r"\s+(?:and|vs\.?|versus|or|aur|और)\s+", re.I)
BOUNDARY = {"the", "of", "between", "compare", "comparison", "a", "an", "is", "are", "what", "whats", "for", "in", "on",
            "mein", "ke", "ki", "ka", "difference", "differ", "differs", "vs", "versus", "better", "than", "which",
            "with", "me", "my", "how", "does", "do", "fark", "farak", "antar", "kya", "hai"}


def comparison_sides(question: str) -> list[str] | None:
    """'Compare the fees of the LIT and SwipeUp credit cards' -> ['Compare the fees of the LIT', 'Compare the fees
    of the SwipeUp credit cards']: each side's name is the run of words next to 'and / vs / or' up to a boundary
    word; each side's query is the question without the other side. None unless it compares exactly two things."""
    if not COMPARE.search(question):
        return None
    joins = list(JOINER.finditer(question))
    if len(joins) != 1:
        return None
    j = joins[0]
    left_tokens = list(re.finditer(r"\S+", question[:j.start()]))
    right_tokens = list(re.finditer(r"\S+", question[j.end():]))
    word = lambda m: re.sub(r"[^\w+]", "", m.group(0).lower())      # noqa: E731
    i = len(left_tokens)
    while i > 0 and word(left_tokens[i - 1]) not in BOUNDARY:
        i -= 1
    if i == len(left_tokens):
        return None
    left_start = left_tokens[i].start()
    n = 0
    while n < len(right_tokens) and word(right_tokens[n]) in BOUNDARY:          # 'and a regular FD'
        n += 1
    right_from = n
    while n < len(right_tokens) and word(right_tokens[n]) not in BOUNDARY:
        n += 1
    if n == right_from:
        return None
    right_start = j.end() + right_tokens[right_from].start()
    right_end = j.end() + right_tokens[n - 1].end()
    left_name = question[left_start:j.start()].strip()
    right_name = question[right_start:right_end].strip()
    if "," in left_name or re.sub(r"\W", "", left_name.lower()) == re.sub(r"\W", "", right_name.lower()):
        return None                                   # 3+ items ('NEFT, RTGS and IMPS'): one normal search
    tail = re.sub(r"^[\w+]+", "", question[right_end:]) if question[right_end:right_end + 1].isalnum() else question[right_end:]
    side_a = (question[:j.start()] + tail).strip()                   # without ' and <right>'
    side_b = (question[:left_start] + question[right_start:]).strip()  # without '<left> and '
    return [side_a, side_b]


def merge_sides(question: str, parts: list["SearchResult"], k: int) -> "SearchResult":
    """Interleave the sides' sources (best first, no duplicates) so each named product gets an equal share."""
    out, seen = [], set()
    lists = [list(p.sources) for p in parts]
    while len(out) < k and any(lists):
        for lst in lists:
            while lst:
                src = lst.pop(0)
                key = (src.get("id"), src.get("url"), (src.get("text") or "")[:80])
                if key not in seen:
                    seen.add(key)
                    out.append(src)
                    break
            if len(out) >= k:
                break
    timings = {"compare_sides": len(parts)}
    for p in parts:
        for name, ms in p.timings_ms.items():
            timings[name] = timings.get(name, 0) + ms
    return SearchResult(query=question, version=parts[0].version, sources=out, timings_ms=timings,
                        keywords=" | ".join(p.keywords for p in parts if p.keywords))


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

    def fee_tables(self, conn, vid: int, question: str, types: list[str], accounts: list[str], timings: dict) -> list:
        """A charge question naming no account: the fee-page tables that mention the charge, for every account
        (see fee_matrix). Heading + text, because the row says 'Annual Fees' and its section says 'Debit Card'."""
        if "charges" not in types or not accounts or ranking.named_accounts(accounts, question):
            return []
        if CARD_PRODUCT.search(question):            # credit-card / loan fees are not on the account fee page (B061)
            return []
        want = fee_matrix.charge_words(question)
        if not want:
            return []
        t = time.monotonic()
        rows = conn.execute(f"""SELECT {', '.join(COLS)} FROM chunks
                                WHERE index_version = %s AND kind = 'table' AND heading LIKE %s
                                  AND to_tsvector('simple', heading || ' ' || text) @@ to_tsquery('simple', %s)""",
                            (vid, f"%{ranking.FEE_SUFFIX}%", fee_matrix.tsquery(want))).fetchall()
        timings["fees_across"] = round((time.monotonic() - t) * 1000)
        return rows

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
    def search(self, question: str, k: int = TOP_K, rank_query: str | None = None,
               typed: str | None = None) -> SearchResult:
        """question: what to search for (already rewritten). rank_query: text used for ranking boosts
        (defaults to the question). typed: what the user actually typed - 3 words or fewer is a topic search
        ('FD', 'pan'), where the topic's own main page gets a boost.
        Comparisons ('Compare LIT and SwipeUp fees') search each side on its own and share the k places."""
        sides = comparison_sides(rank_query or question)
        if sides:
            parts = [self.search_one(side, k, None, None, whole=rank_query or question) for side in sides]
            return merge_sides(question, parts, k)
        return self.search_one(question, k, rank_query, typed)

    def search_one(self, question: str, k: int = TOP_K, rank_query: str | None = None,
                   typed: str | None = None, whole: str | None = None) -> SearchResult:
        """whole: the full question when this is one side of a comparison ('LIT' of 'LIT vs SwipeUp credit cards')."""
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
            meaning = conn.execute(f"""SELECT id, 1 - (embedding <=> %s::vector) FROM chunks WHERE {version_filter(vid)}
                                       ORDER BY embedding <=> %s::vector LIMIT %s""",      # literal: uses v<N>'s index
                                   (lit, lit, CANDIDATES)).fetchall()
            timings["meaning"] = round((time.monotonic() - t1) * 1000)
            t2 = time.monotonic()
            word_ids, keyword_used = self.keyword_search(conn, vid, question)
            timings["keywords"] = round((time.monotonic() - t2) * 1000)
            rq = rank_query or question
            table_rows = []
            types = ranking.number_types(rq)
            if types:
                t3 = time.monotonic()
                conn.execute("SET enable_indexscan = off")     # exact: the vector index would skip filtered rows
                table_rows = conn.execute("""SELECT id, 1 - (embedding <=> %s::vector) FROM chunks
                                             WHERE index_version = %s AND kind = 'table' AND content_type = ANY(%s)
                                             ORDER BY embedding <=> %s::vector LIMIT %s""",
                                          (lit, vid, types, lit, TABLE_CANDIDATES)).fetchall()
                conn.execute("RESET enable_indexscan")
                timings["tables"] = round((time.monotonic() - t3) * 1000)
            ids = list(dict.fromkeys([r[0] for r in meaning] + word_ids + [r[0] for r in table_rows]))
            rows = conn.execute(f"SELECT {', '.join(COLS)} FROM chunks WHERE id = ANY(%s)", (ids,)).fetchall() if ids else []
            accounts = self.fee_accounts(conn, vid)
            fee_rows = [] if whole and CARD_PRODUCT.search(whole) else self.fee_tables(conn, vid, rq, types, accounts,
                                                                                        timings)
        chunks = {r[0]: dict(zip(COLS, r, strict=True)) for r in rows}
        sim = {cid: float(s) for cid, s in table_rows}
        sim.update({cid: float(s) for cid, s in meaning})
        m_rank = {cid: n + 1 for n, (cid, _) in enumerate(meaning)}
        w_rank = {cid: n + 1 for n, cid in enumerate(word_ids)}
        # third list: plain tables only - Green / Bulk / Business / FCNR tables still compete through the other two
        plain = [(cid, float(s)) for cid, s in table_rows
                 if cid in chunks and ranking.segment_penalty(chunks[cid], rq) == 1.0]
        best_table = plain[0][1] if plain else 0.0
        best_meaning = float(meaning[0][1]) if meaning else 0.0
        tables = [cid for cid, s in plain if s >= best_table - TABLE_MARGIN][:TABLE_KEEP] \
            if plain and best_table >= best_meaning - TABLE_MAX_GAP else []
        t_rank = {cid: n + 1 for n, cid in enumerate(tables)}
        fused = ranking.rrf([cid for cid, _ in meaning], word_ids, tables)
        topic = set(query_words(typed)) if typed and len(re.findall(r"\w+", typed)) <= TOPIC_MAX_WORDS else None
        picked = ranking.select(chunks, fused, rq, k, ranking.named_accounts(accounts, rq), topic_words=topic)
        sources = []
        for cid, score in picked:
            c = chunks[cid]
            c.update(score=round(score, 5), similarity=sim.get(cid), meaning_rank=m_rank.get(cid),
                     keyword_rank=w_rank.get(cid), table_rank=t_rank.get(cid))
            sources.append(c)
        if fee_rows:                       # a charge, no account named: one source with every account's row
            across = fee_matrix.build(rq, [dict(zip(COLS, r, strict=True)) for r in fee_rows], accounts)
            if across:
                sources = [across] + [s for s in sources if ranking.FEE_SUFFIX not in (s.get("heading") or "")][:k - 1]
        timings["total"] = round((time.monotonic() - t0) * 1000)
        return SearchResult(question, vid, sources, timings, keyword_used)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question")
    ap.add_argument("--k", type=int, default=TOP_K)
    ap.add_argument("--debug", action="store_true", help="also print the start of each source's text")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")      # Windows: '> file.txt' would fail on '₹'
    except Exception:
        pass
    from core.config import load_settings
    res = Searcher(load_settings()).search(args.question, args.k)
    if res.version is None:
        raise SystemExit("No active index version - run 'python -m ingest.activate'.")
    print(f"Index version {res.version} | keywords: {res.keywords or '-'} | time: {res.timings_ms}")
    for n, s in enumerate(res.sources, 1):
        sim = f"{s['similarity']:.3f}" if s["similarity"] is not None else "  -  "
        date = s["effective_date"] or (f"checked {s['checked_date']}" if s["checked_date"] else "")
        print(f"\nS{n}  score {s['score']:.4f}  sim {sim}  ranks meaning {s['meaning_rank'] or '-'} / "
              f"keywords {s['keyword_rank'] or '-'} / tables {s.get('table_rank') or '-'}  "
              f"[{s['content_type']}, {s['kind']}] {date}")
        print(f"    {(s['title'] or '')[:90]}")
        if s["heading"]:
            print(f"    > {s['heading'][:110]}")
        print(f"    {s['url']}")
        if s.get("across_accounts"):                  # the one-charge-every-account table: show it whole
            print("    " + s["text"].replace("\n", "\n    "))
        elif args.debug:
            print("    " + s["text"][:300].replace("\n", " | "))


if __name__ == "__main__":
    main()