from contextlib import contextmanager

from core.retrieval.search import Searcher, keyword_plan, keyword_query, query_words


def test_keyword_query_is_tsquery_safe():
    assert keyword_query("What is the annual fee of the Zenith+ credit card?") == "annual | fee | zenith | plus | credit | card"
    assert keyword_query("FD rate 7.60% for 444 days") == "fd | rate | 7 | 60 | 444 | days | fixed | deposit"
    assert keyword_query("?? !!") == ""


class FakeEmbedder:
    calls = 0

    def embed(self, texts, kind):
        FakeEmbedder.calls += 1
        return [[0.1] * 768 for _ in texts]


ROWS = {
    1: (1, "https://www.au.bank.in/blogs/fd-tips", "FD tips | AU", "Tips", "text", "blog", None, None, "h", "t"),
    2: (2, "https://www.au.bank.in/interest-rates/fixed-deposit", "FD Interest Rates | AU", "Rates", "table", "rates",
        None, None, "h", "t"),
}


class FakeConn:
    def __init__(self):
        self.sql = None

    def execute(self, sql, params=()):
        self.sql = sql
        return self

    def fetchone(self):
        if "index_versions" in self.sql:
            return (6,)
        if "count(*)" in self.sql:
            return (100,)
        return None

    def fetchall(self):
        s = self.sql
        if "SELECT DISTINCT heading" in s:
            return []
        if "embedding <=>" in s:
            return [(1, 0.80), (2, 0.78)]          # the blog is slightly closer by meaning
        if "to_tsquery" in s and "count(*)" not in s:
            return [(1,), (2,)]
        if "WHERE id = ANY" in s:
            return list(ROWS.values())
        return []

    def rollback(self):
        pass


def test_rates_page_beats_blog_and_query_vector_is_cached():
    conn = FakeConn()

    @contextmanager
    def connect():
        yield conn

    s = Searcher(settings=None, embedder=FakeEmbedder(), connect=connect)
    res = s.search("FD interest rates for senior citizens")
    assert res.version == 6 and [x["id"] for x in res.sources] == [2, 1]
    assert res.sources[1]["similarity"] == 0.80 and res.best_similarity == 0.80
    s.search("FD interest rates for senior citizens")
    assert FakeEmbedder.calls == 1


def test_rare_words_are_required_first():
    share = {"annual": 0.05, "fee": 0.2, "zenith": 0.004, "plus": 0.02, "credit": 0.1, "card": 0.3}
    words = ["annual", "fee", "zenith", "plus", "credit", "card"]
    assert keyword_plan(words, share) == ["zenith & plus", "zenith | plus", "annual | fee | zenith | plus | credit | card"]
    assert keyword_plan(["savings", "account"], {"savings": 0.2, "account": 0.4}) == ["savings | account"]


def test_question_filler_is_not_a_keyword():
    words = query_words("What interest rate does AU Bank give on a 2 year FD right now?")
    assert "give" not in words and "right" not in words and "now" not in words
    assert {"interest", "rate", "2", "year", "fd"} <= set(words)
    assert "current" in query_words("current account charges")       # a product word, kept
    assert query_words("FD rate batao") == ["fd", "rate", "fixed", "deposit"]      # short form kept + expanded


class TableConn(FakeConn):
    """Meaning search finds only the Green FD table; the exact rate-table search finds both."""
    def fetchall(self):
        s = self.sql
        if "kind = 'table'" in s:
            return [(3, 0.72), (2, 0.66)]
        if "embedding <=>" in s:
            return [(3, 0.72), (1, 0.70)]
        if "to_tsquery" in s:
            return [(1,)]
        if "WHERE id = ANY" in s:
            return list(ROWS.values()) + [
                (3, "https://www.au.bank.in/interest-rates/green-fd-interest-rates", "AU Green Fixed Deposit Interest Rates",
                 "Planet First - AU Green Fixed Deposit > 1) Domestic", "table", "rates", None, None, "h", "t")]
        return super().fetchall()


def test_rate_question_brings_the_plain_rate_table():
    conn = TableConn()

    @contextmanager
    def connect():
        yield conn

    res = Searcher(settings=None, embedder=FakeEmbedder(), connect=connect).search("2 year FD interest rate")
    ids = [x["id"] for x in res.sources]
    assert ids[0] == 2                                   # the regular FD table, though meaning search missed it
    top = res.sources[0]
    assert top["table_rank"] == 1 and top["meaning_rank"] is None and top["similarity"] == 0.66
    assert 3 not in ids                                  # the unasked Green table is left out (plain table found)
    assert "tables" in res.timings_ms


def test_no_table_search_for_other_questions():
    conn = TableConn()

    @contextmanager
    def connect():
        yield conn

    res = Searcher(settings=None, embedder=FakeEmbedder(), connect=connect).search("how to open an account")
    assert "tables" not in res.timings_ms and all(x["table_rank"] is None for x in res.sources)


class ManyTablesConn(TableConn):
    def fetchall(self):
        if "kind = 'table'" in self.sql:
            return [(2, 0.77), (1, 0.69)]              # the asked product's table, then another product's
        return super().fetchall()


def test_only_tables_close_to_the_best_enter_the_list():
    conn = ManyTablesConn()

    @contextmanager
    def connect():
        yield conn

    res = Searcher(settings=None, embedder=FakeEmbedder(), connect=connect).search("savings interest rate")
    ranks = {x["id"]: x["table_rank"] for x in res.sources}
    assert ranks[2] == 1 and ranks.get(1) is None       # 0.69 is more than 0.05 below 0.77


class WeakTablesConn(TableConn):
    def fetchall(self):
        s = self.sql
        if "kind = 'table'" in s:
            return [(2, 0.56)]                         # best table far below the best meaning match
        if "embedding <=>" in s:
            return [(1, 0.70)]
        return super().fetchall()


def test_weak_tables_are_ignored():
    conn = WeakTablesConn()

    @contextmanager
    def connect():
        yield conn

    res = Searcher(settings=None, embedder=FakeEmbedder(), connect=connect).search("Altura vs Vetta fees")
    assert all(x["table_rank"] is None for x in res.sources)


def test_vector_query_names_the_version_literally():
    from core.db import vector_index, version_filter
    assert version_filter(9) == "index_version = 9" and vector_index(9) == "chunks_embedding_v9"
    import pytest
    with pytest.raises(ValueError):
        version_filter("9; DROP TABLE chunks")                      # int only - nothing else reaches the SQL