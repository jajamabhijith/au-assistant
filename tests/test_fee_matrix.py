from contextlib import contextmanager
from datetime import date

from core.answering.prompts import REWRITE_PROMPT, SYSTEM_PROMPT, format_sources
from core.retrieval import fee_matrix
from core.retrieval.search import COLS, Searcher

FEE_URL = "https://www.au.bank.in/service-fee"
SUFFIX = " - Service Fees and Charges"


def fee_chunk(cid, account, section, rows, header="| Particulars | Charges |"):
    text = "\n".join([header, "|---|---|"] + [f"| {a} | {b} |" for a, b in rows])
    return {"id": cid, "url": FEE_URL, "title": "Service Fees | AU", "kind": "table", "content_type": "charges",
            "heading": f"Service Fees > {account}{SUFFIX} > {account}: {section}", "effective_date": date(2026, 4, 5),
            "checked_date": date(2026, 12, 7), "header": "h", "text": text}


ACCOUNTS = ["AU Digital Savings Account", "AU Kids Savings Account", "AU Royale Savings Account",
            "AU Value Savings Account", "AU BSBDA Savings Account"]
CHUNKS = [
    fee_chunk(1, ACCOUNTS[0], "Payment And Collection Services", [("RTGS - Branch", "INR 10 per transaction"),
                                                                  ("NEFT - Branch", "INR 2")]),
    fee_chunk(2, ACCOUNTS[1], "Payment And Collection Services", [("RTGS - Branch", "INR 10 per transaction")]),
    fee_chunk(3, ACCOUNTS[2], "Payment And Collection Services", [("RTGS - Branch", "Free")]),
    fee_chunk(4, ACCOUNTS[3], "Payment And Collection Services", [("RTGS - Branch", "INR 10 per transaction")]),
    fee_chunk(5, ACCOUNTS[0], "Debit Card", [("Annual Fees", "Nil"), ("Replacement", "INR 200")]),
    fee_chunk(6, ACCOUNTS[1], "Debit Card", [("Annual Fees", "INR 150")]),
    fee_chunk(7, ACCOUNTS[2], "Debit Card", [("Annual fee", "Nil")]),
]


def test_charge_words_keep_only_the_charge():
    assert fee_matrix.charge_words("What are the RTGS charges for all account types, online and branch?") == ["rtgs"]
    assert fee_matrix.charge_words("What is the annual fee for a debit card?") == ["annual", "debit", "card"]
    assert {"maint", "minim", "balan"} <= set(fee_matrix.charge_words("charge for not maintaining minimum balance"))
    assert fee_matrix.matches(["maint"], "Non-maintenance of minimum balance")
    assert fee_matrix.charge_words("What are the charges?") == []
    assert fee_matrix.tsquery(["rtgs", "maint"]) == "rtgs:* & maint:*"


def test_rtgs_grouped_across_accounts():
    src = fee_matrix.build("What are the RTGS charges?", CHUNKS, ACCOUNTS)
    t = src["text"]
    assert "| RTGS - Branch | INR 10 per transaction | 3: AU Digital Savings Account, AU Kids Savings Account, " \
           "AU Value Savings Account |" in t
    assert "| RTGS - Branch | Free (NIL) | 1: AU Royale Savings Account |" in t
    assert "NEFT" not in t                                          # only the asked charge
    assert "5 accounts on the page; 4 list this charge" in t
    assert "does not list this charge (1): AU BSBDA Savings Account" in t
    assert "ACROSS ALL ACCOUNTS" in src["heading"] and src["url"] == FEE_URL
    assert str(date(2026, 4, 5)) in src["header"] and src["across_accounts"] == 4


def test_row_matched_with_its_section():
    src = fee_matrix.build("What is the annual fee for a debit card?", CHUNKS, ACCOUNTS)
    t = src["text"]
    assert "Debit Card: Annual Fees | Free (NIL) | 1: AU Digital" in t and "INR 150 | 1: AU Kids" in t
    assert "Replacement" not in t


def test_too_few_accounts_or_no_charge_word_gives_nothing():
    assert fee_matrix.build("What are the NEFT charges?", CHUNKS, ACCOUNTS) is None      # one account only
    assert fee_matrix.build("What are the charges?", CHUNKS, ACCOUNTS) is None


def test_several_amount_columns_are_labelled():
    c = [fee_chunk(i, a, "Payment And Collection Services", [("RTGS", "INR 10 | Free")],
                   header="| Particulars | Branch | Online |") for i, a in enumerate(ACCOUNTS[:3])]
    src = fee_matrix.build("RTGS charges", c, ACCOUNTS[:3])
    assert "Branch: INR 10; Online: Free" in src["text"]


def row(c):
    return tuple(c[k] for k in COLS)


class FeeConn:
    def __init__(self):
        self.sql, self.params, self.fee_query = None, (), None

    def execute(self, sql, params=()):
        self.sql, self.params = sql, params
        if "heading || ' ' || text" in sql:
            self.fee_query = params[-1]
        return self

    def fetchone(self):
        return (6,) if "index_versions" in self.sql else (100,)

    def fetchall(self):
        s = self.sql
        if "SELECT DISTINCT heading" in s:
            return [(c["heading"],) for c in CHUNKS] + [(f"Service Fees > {ACCOUNTS[4]}{SUFFIX}",)]
        if "heading || ' ' || text" in s:
            return [row(c) for c in CHUNKS]
        if "embedding <=>" in s:
            return [(1, 0.8), (2, 0.79)]
        if "to_tsquery" in s and "count(*)" not in s:
            return [(1,), (2,)]
        if "WHERE id = ANY" in s:
            return [row(c) for c in CHUNKS if c["id"] in (1, 2)]
        return []

    def rollback(self):
        pass


class Emb:
    def embed(self, texts, kind):
        return [[0.1] * 768 for _ in texts]


def search(q, conn):
    @contextmanager
    def connect():
        yield conn
    return Searcher(settings=None, embedder=Emb(), connect=connect).search(q)


def test_search_puts_the_across_accounts_source_first():
    conn = FeeConn()
    res = search("What are the RTGS charges?", conn)
    assert res.sources[0]["id"] == -1 and "ACROSS ALL ACCOUNTS" in res.sources[0]["heading"]
    assert all(" - Service Fees and Charges" not in (s["heading"] or "") for s in res.sources[1:])
    assert conn.fee_query == "rtgs:*" and "fees_across" in res.timings_ms
    assert "[S1]" in format_sources(res.sources)


def test_named_account_keeps_the_normal_sources():
    conn = FeeConn()
    res = search("What are the RTGS charges for the AU Kids Savings Account?", conn)
    assert conn.fee_query is None and all(s["id"] != -1 for s in res.sources)


def test_prompts_cover_partial_accounts_and_scope_follow_ups():
    assert "12. ACCOUNTS." in SYSTEM_PROMPT and "never \"all accounts\"" in SYSTEM_PROMPT
    assert "13. STYLE." in SYSTEM_PROMPT
    assert "only give all account types" in REWRITE_PROMPT


def test_nil_and_free_are_one_group():
    c = [fee_chunk(1, ACCOUNTS[0], "Payment And Collection Services", [("RTGS carried out at branch", "NIL")]),
         fee_chunk(2, ACCOUNTS[1], "Payment And Collection Services", [("RTGS Carried out at Branch", "Free")]),
         fee_chunk(3, ACCOUNTS[2], "Payment And Collection Services", [("RTGS carried out at branch", "No charge.")]),
         fee_chunk(4, ACCOUNTS[3], "Payment And Collection Services", [("RTGS carried out at branch", "INR 10")])]
    t = fee_matrix.build("RTGS charges", c, ACCOUNTS[:4])["text"]
    assert "| Free (NIL) | 3:" in t and "| INR 10 | 1:" in t