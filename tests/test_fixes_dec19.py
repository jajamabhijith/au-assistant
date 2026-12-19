"""Fixes from the LLM-judged benchmark (Dec 19)."""
from core.assistant.routing import detect
from core.retrieval.ranking import plus_mismatch
from core.retrieval.search import SearchResult, comparison_sides, merge_sides


def test_hypothetical_balance_is_a_rate_question():          # B327
    assert detect("What if my balance is 15 lakh?", "") == "answer"
    assert detect("agar mera balance 2 lakh hai to kitna byaj milega?", "") == "answer"
    assert detect("My balance is 50,000, what interest will I get?", "") == "answer"
    assert detect("What is my account balance?", "") == "personal"
    assert detect("mera balance kitna hai", "") == "personal"


def test_plus_variants_are_different_products():              # B224 / B225
    z = {"url": "https://www.au.bank.in/personal-banking/credit-cards/zenith-credit-card", "title": "AU Zenith Credit Card"}
    zp = {"url": "https://www.au.bank.in/personal-banking/credit-cards/zenith-plus-credit-card", "title": "AU Zenith+ Credit Card"}
    assert plus_mismatch(zp, "What is the Zenith annual fee?") and not plus_mismatch(z, "What is the Zenith annual fee?")
    assert plus_mismatch(z, "zenith plus lounge access") and not plus_mismatch(zp, "What is the Zenith+ fee?")
    assert not plus_mismatch(z, "Compare Zenith and Zenith+") and not plus_mismatch(zp, "Compare Zenith and Zenith+")
    assert not plus_mismatch(z, "What is the LIT card fee?")


def test_comparison_sides():                                   # B212 / B220 / T13
    assert comparison_sides("Compare the fees of the LIT and SwipeUp credit cards.") == [
        "Compare the fees of the LIT", "Compare the fees of the SwipeUp credit cards."]
    assert comparison_sides("What is the difference between a tax saver FD and a regular FD?") == [
        "What is the difference between a tax saver FD", "What is the difference between a regular FD?"]
    assert comparison_sides("Compare the AU Royale and AU Platinum savings accounts.")[1] == \
        "Compare the AU Platinum savings accounts."
    for q in ("What is the FD rate for 1 year and 2 years?", "What is the difference between NEFT, RTGS and IMPS?",
              "Is FD better or RD?", "How does an RD differ from an FD?"):
        assert comparison_sides(q) is None, q


def test_merge_sides_shares_places():
    a = SearchResult("a", 10, [{"id": i, "url": f"a{i}", "text": "x", "similarity": 0.7} for i in range(6)], {"embed": 5})
    b = SearchResult("b", 10, [{"id": 10 + i, "url": f"b{i}", "text": "y", "similarity": 0.8} for i in range(6)], {"embed": 7})
    m = merge_sides("q", [a, b], 6)
    assert [s["id"] for s in m.sources] == [0, 10, 1, 11, 2, 12] and m.timings_ms["embed"] == 12
    assert m.best_similarity == 0.8


SRC = [{"kind": "table", "content_type": "rates", "effective_date": "2026-09-01", "heading": "FD > Retail FD rates",
        "text": "| 30 m to 36 m | 7.40% | 7.65% |", "url": "u1", "header": "Effective: 2026-09-01", "title": "FD"},
       {"kind": "table", "content_type": "rates", "effective_date": "2026-06-10", "heading": "FD > Senior Citizen FD rates",
        "text": "| 30 m to 36 m | 7.90% | 8.17% |", "url": "u2", "header": "Effective: 2026-06-10", "title": "FD"}]


def test_date_mixups():                                         # B002
    from core.answering.answer import date_mixups, date_note
    bad = "General 7.40% p.a. [1]; senior 7.90% p.a. [2]. Effective date for these rates: 1 September 2026."
    m = date_mixups(bad, SRC)
    assert [x["date"] for x in m] == ["2026-06-10"] and date_note(m) == '7.90% from "Senior Citizen FD rates" (effective 10 Jun 2026)'
    assert date_mixups("General 7.40% (effective 1 Sept 2026) [1]; senior 7.90% (w.e.f. 10 June 2026) [2].", SRC) == []
    assert date_mixups("General 7.40% p.a. [1]", SRC) == []                       # one table only
    same = [dict(SRC[0]), {**SRC[1], "text": "| 30 m to 36 m | 7.40% |"}]           # figure in both: not tied
    assert date_mixups(bad, same) == []


def test_graph_retries_then_adds_dates():
    from core.assistant.graph import build
    from core.retrieval.search import SearchResult
    from tests.test_graph import LLM, Router, visited

    class DatedSearcher:
        def search(self, q, k=8, rank_query=None, typed=None):
            return SearchResult(q, 8, [{**x, "similarity": 0.8, "score": 1.0} for x in SRC], {"total": 3})
    bad = "General 7.40% p.a. [1]; senior 7.90% p.a. [2]. Effective date for these rates: 1 September 2026."
    g = build(LLM(bad, bad), DatedSearcher(), Router(verify=False))
    path = visited(g, message="highest FD rate?", history=[])
    assert path.count("generate") == 2 and "repair" in path and path[-2:] == ["finalize", "wrap_up"]


def test_vague_questions_ask_which_product():                    # B320 / B325
    from core.assistant.routing import Router, is_vague
    for q in ("limit kitna hai?", "शुल्क कितना है?", "What is the annual fee?", "How do I apply?", "How do I close it?"):
        assert is_vague(q, q, []), q
    for q in ("Zenith+ annual fee?", "What is the RTGS charge?", "debit card limit kitna hai?", "What is the repo rate?",
              "What is DICGC?", "How do I reset my password?"):
        assert not is_vague(q, q, []), q
    assert not is_vague("What is its annual fee?", "What is its annual fee?", [{"role": "user", "content": "Zenith"}])
    r = Router.__new__(Router)
    r.links = {}
    assert r.route("limit kitna hai?", "limit kitna hai?", []).name == "clarify"
    assert r.route("limit kitna hai?", "limit kitna hai?", []).fixed


def test_clarify_reply_in_three_languages():
    from core.answering.replies import REPLIES
    assert set(REPLIES["clarify"]) == {"english", "hindi", "hinglish"} and "FD" in REPLIES["clarify"]["english"]


def test_wrong_variant_dropped_when_right_one_present():          # B224 re-run
    from core.retrieval.ranking import select
    chunks = {1: {"url": "https://www.au.bank.in/nri-banking/credit-cards/zenith-plus-credit-card", "title": "AU Zenith+ Credit Card",
                  "heading": "Fees", "text": "Rs 4,999", "content_type": "product", "kind": "text"},
              2: {"url": "https://www.au.bank.in/personal-banking/credit-cards/zenith-credit-card", "title": "AU Zenith Credit Card",
                  "heading": "Fees", "text": "Rs 2,999", "content_type": "product", "kind": "text"}}
    picked = [c for c, _ in select(chunks, {1: 0.9, 2: 0.3}, "Tell me about the AU Zenith credit card", 8)]
    assert picked == [2]
    both = [c for c, _ in select(chunks, {1: 0.9, 2: 0.3}, "Compare Zenith and Zenith+", 8)]
    assert set(both) == {1, 2}


def test_no_account_fee_table_for_card_questions():                 # B061 re-run
    from core.retrieval.search import CARD_PRODUCT
    assert CARD_PRODUCT.search("Which AU credit card has no annual fee?")
    assert not CARD_PRODUCT.search("What is the debit card annual fee?")


def test_label_lists_removed():                                     # B306 re-run
    from core.answering.answer import scrub
    out = scrub("rates 7.90% tak ja rahe hain (jaise S1, S2, S3 me dikhaya gaya hai) aur regular 7.40% hain.")
    assert "the source" not in out and "S1" not in out and "7.90%" in out and "7.40%" in out


def test_days_tenure_note():                                          # B336 re-run
    from core.answering.slabs import days_note
    t = ("| Tenures | Rate |\n|---|---|\n| 7 Days to 1 Month 15 Days | 3.50% |\n| 12 Months 1 Day to 15 Months | 7.10% |\n"
         "| 24 Months 1 Day to 30 Months | 7.10% |\n| 30 Months 1 Day to 36 Months | 7.40% |")
    src = [{"text": t}]
    assert "'30 Months 1 Day to 36 Months'" in days_note("FD interest rate for 1000 days?", src)
    assert "'12 Months 1 Day to 15 Months'" in days_note("400 din ki FD", src)
    n7 = days_note("FD for 7 days", src)
    assert "'7 Days to 1 Month 15 Days'" in n7 and "edge" not in n7
    assert "'30 Months 1 Day to 36 Months'" in days_note("914 days", src) and "edge" in days_note("914 days", src)
    assert days_note("2 saal ki FD", src) == ""


def test_card_comparison_side_skips_account_fee_tables():          # B212: 'LIT' side got savings-account fee tables
    from core.retrieval.search import Searcher
    s = Searcher.__new__(Searcher)
    calls = []
    s.search_one = lambda side, k, rq, typed, whole=None: calls.append((side, whole)) or SearchResult(side, 10, [], {})
    s.search("Compare the fees of the LIT and SwipeUp credit cards")
    assert calls and all(w and "credit cards" in w for _, w in calls)