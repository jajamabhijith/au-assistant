from datetime import date

from core.assistant.graph import MAX_ATTEMPTS, build, run
from core.assistant.pipeline import Assistant
from core.assistant.routing import Router
from core.providers.base import LLMResult
from core.retrieval.search import SearchResult

SRC = [{"id": 1, "url": "https://www.au.bank.in/report-unauthorised-transactions", "title": "Report Unauthorised Transactions",
        "header": "Page: Report\nType: support | Checked: 2026-12-07", "kind": "text", "heading": "Block",
        "text": "Call 1800 1200 1200 and press 2 to block your card.", "content_type": "support",
        "effective_date": None, "checked_date": date(2026, 12, 7), "similarity": 0.75, "keyword_rank": 1}]


class Searcher:
    calls = 0

    def search(self, q, k=8, rank_query=None):
        Searcher.calls += 1
        return SearchResult(q, 8, SRC, {"total": 3})


class LLM:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), 0

    def chat(self, messages, **kw):
        self.calls += 1
        if kw.get("json_mode"):                       # the rewrite step
            return LLMResult('{"search_query": "block stolen debit card", "rewritten": true}', "fast")
        return LLMResult(self.answers.pop(0), "main", 900, 80)


def visited(graph, **inp):
    """Node names in the order the graph ran them."""
    names = []
    for step in graph.stream({"attempts": 0, "tokens_in": 0, "tokens_out": 0, "notes": [], "timings": {}, **inp},
                             stream_mode="updates"):
        names += list(step)
    return names


def test_happy_path_and_actions():
    llm = LLM("Call 1800 1200 1200 and press 2 to block it [S1].\nFOLLOW-UPS: How do I get a new card? | Fees?")
    bot = Assistant(settings=None, llm=llm, searcher=Searcher(), router=Router(verify=False))
    u, a = bot.ask("My debit card is stolen", [])
    assert a.status == "answered" and a.route == "urgent" and "[1]" in a.text
    assert [x["label"] for x in a.actions][:2] == ["Call customer care", "Report unauthorised transaction"]
    assert a.tokens_in == 900 and "all" in a.timings_ms and "search" in a.timings_ms
    llm.answers.append("Call 1800 1200 1200 and press 2 [S1].")
    assert visited(bot.graph, message="My debit card is stolen", history=[]) == [
        "understand", "route", "search", "generate", "verify", "finalize", "wrap_up"]


def test_retry_loop_is_bounded():
    llm = LLM("Press 9 and pay ₹4,999 [S1].", "Press 9 and pay ₹4,999 [S1].", "should never be used")
    g = build(llm, Searcher(), Router(verify=False))
    path = visited(g, message="How do I block my card?", history=[])
    assert path.count("generate") == MAX_ATTEMPTS and path[-2:] == ["unverified", "wrap_up"] and llm.calls == MAX_ATTEMPTS


def test_greeting_path_skips_search_and_model():
    Searcher.calls = 0
    llm = LLM()
    g = build(llm, Searcher(), Router(verify=False))
    assert visited(g, message="hello", history=[]) == ["understand", "route", "fixed_reply", "wrap_up"]
    assert Searcher.calls == 0 and llm.calls == 0


def test_run_returns_understanding_and_answer():
    u, a = run(build(LLM("Press 2 to block [S1]."), Searcher(), Router(verify=False)), "How do I block my card?", [])
    assert u.masked == "How do I block my card?" and a.status == "answered"


def test_diagram():
    text = build(None, None, None).get_graph().draw_mermaid()
    for node in ("understand", "route", "search", "generate", "verify", "finalize", "unverified", "not_found",
                 "fixed_reply", "error_reply", "wrap_up"):
        assert node in text