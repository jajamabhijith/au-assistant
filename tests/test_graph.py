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

    def search(self, q, k=8, rank_query=None, typed=None):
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


def test_repair_keeps_the_confirmed_part():
    bad = ("Call 1800 1200 1200 and press 2 to block your card [S1].\n"
           "- Keep your card details ready [S1]\n"
           "- Also bring Form 16 [S1]")
    llm = LLM(bad, bad)
    g = build(llm, Searcher(), Router(verify=False))
    path = visited(g, message="How do I block my card?", history=[])
    assert path[-4:] == ["verify", "repair", "finalize", "wrap_up"]
    u, a = run(build(LLM(bad, bad), Searcher(), Router(verify=False)), "How do I block my card?", [])
    assert a.status == "answered" and "Form 16" not in a.text and "press 2" in a.text


def test_drop_unsupported_rows_and_sentences():
    from core.answering.answer import drop_unsupported, repaired
    text = ("Block it in the app [S1]. You can also pay ₹4,999 [S1].\n"
            "| Step | Detail |\n|---|---|\n| Call | 1800 1200 1200 [S1] |\n| Fee | ₹4,999 [S1] |")
    out, n = drop_unsupported(text, SRC, "block card")
    assert n == 2 and "4,999" not in out and "Block it in the app" in out and "| Step | Detail |" in out
    assert repaired("Pay ₹4,999 [S1].", SRC, "q") is None                  # nothing confirmed left


LOOP = ("Current accounts [S1]: Current Account – Value, Current Account – Basic, " +
        ", ".join(["Current Account – Samriddhi (duplicate), Current Account – Premium (duplicate), "
                   "Current Account – Maximum (duplicate)"] * 12) + ", Current Account")


def test_loop_detected_and_collapsed():
    from core.answering.answer import collapse_repeats, looped
    assert looped(LOOP)
    assert not looped("Call 1800 1200 1200 and press 2 to block your card [S1]. Then call 1800 1200 1200 again.")
    names = ", ".join(f"AU {n} Savings Account" for n in ["Digital", "Kids", "Value", "Lite", "Royale", "Ivy", "Women"])
    assert not looped(f"RTGS is free for {names} [S1].")         # a real long list is not a loop
    clean = collapse_repeats(LOOP + "\nCall 1800 1200 1200 [S1].")
    assert "(duplicate)" not in clean and clean.count("Samriddhi") == 1 and not looped(clean)


def test_looping_draft_is_retried_with_a_note():
    llm = LLM(LOOP, "Call 1800 1200 1200 and press 2 to block it [S1].")
    g = build(llm, Searcher(), Router(verify=False))
    path = visited(g, message="How do I block my card?", history=[])
    assert path.count("generate") == 2 and path[-2:] == ["finalize", "wrap_up"]


def test_looping_twice_is_cleaned_not_shown():
    loop2 = "Call 1800 1200 1200 and press 2 to block your card [S1].\n" + \
        ", ".join(["Call 1800 1200 1200 and press 2 to block your card"] * 8) + "\n"
    out = Assistant(settings=None, llm=LLM(loop2, loop2), searcher=Searcher(), router=Router(verify=False)).ask(
        "How do I block my card?", [])[1]
    assert out.status == "answered" and out.text.count("press 2") == 1
    assert any("repeated items removed" in n for n in out.notes)