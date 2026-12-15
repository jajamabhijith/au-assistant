from contextlib import contextmanager

from core.retrieval.search import Searcher, keyword_plan, keyword_query


def test_keyword_query_is_tsquery_safe():
    assert keyword_query("What is the annual fee of the Zenith+ credit card?") == "annual | fee | zenith | plus | credit | card"
    assert keyword_query("FD rate 7.60% for 444 days") == "fd | rate | 7 | 60 | 444 | days"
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