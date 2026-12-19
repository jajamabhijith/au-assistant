"""
The assistant as a LangGraph state graph (Day 3). Every step is a node; every decision is a conditional edge.

    understand ─▶ route ─┬─ guard / fixed route ───────────────────────────────▶ fixed_reply ─┐
                         └─▶ search ─┬─ not enough evidence ───────────────────▶ not_found ───┤
                                     └─▶ generate ─┬─ model error ─────────────▶ error_reply ─┤
                                                   └─▶ verify ─┬─ ok ──────────▶ finalize ────┤
                                                               ├─ bad, retry ─▶ generate      │
                                                               └─ bad again ──▶ repair ─┬─ ok ▶ finalize
                                                                                        └─ no ▶ unverified ─┴─▶ wrap_up ─▶ END

    python -m core.assistant.graph --mermaid docs/pipeline.mmd      # write the diagram (Mermaid) for the docs

The checks themselves (masking, guard, evidence gate, number/date verification, citations, routing) are plain
tested functions in core/assistant/understand.py, core/answering/answer.py and core/assistant/routing.py; the nodes call them.
Conversation memory lives in Postgres (core/assistant/conversation.py: masked, queryable, used by admin and evaluation),
so the graph is invoked per message with the history passed in.
"""

import argparse
import operator
import time
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

from core.answering.answer import (
    SOURCES_LINE,
    Answer,
    enough_evidence,
    fixed,
    generate,
    normalise_citations,
    renumber,
    scrub,
    source_card,
    split_follow_ups,
    unsupported,
    within_budget,
)
from core.answering.replies import examples, reply
from core.assistant.routing import Route
from core.assistant.understand import understand
from core.common.masking import OUTPUT_SKIP, mask_pii

MAX_ATTEMPTS = 2          # first answer + one retry when numbers/dates are not in the sources


def merge(a: dict, b: dict) -> dict:
    return {**(a or {}), **(b or {})}


class State(TypedDict, total=False):
    # input
    message: str
    history: list[dict]
    # filled by the nodes
    u: Any                    # core.assistant.understand.Understanding
    route: Route
    found: Any                # core.retrieval.search.SearchResult
    sources: list[dict]
    draft: str
    follow_ups: list[str]
    model: str
    bad: list[str]
    repaired: bool
    looped: bool              # the draft repeated itself until the token limit
    date_mixups: list         # rates from tables with different dates, but the answer gives one date
    error: str
    attempts: int
    answer: Answer
    tokens_in: Annotated[int, operator.add]
    tokens_out: Annotated[int, operator.add]
    notes: Annotated[list[str], operator.add]
    timings: Annotated[dict, merge]


def build(llm, searcher, router=None, fast_model: str | None = None, model: str | None = None):
    """Compile the graph with its dependencies (LLM, searcher, router)."""

    # ---------- nodes ----------
    def understand_node(s: State) -> dict:
        if s.get("u") is not None:                    # already understood (answer() wrapper, tests)
            return {}
        t0 = time.monotonic()
        u = understand(s["message"], s.get("history") or [], llm, fast_model)
        return {"u": u, "timings": {"understand": ms(t0)}}

    def route_node(s: State) -> dict:
        u = s["u"]
        if not router:
            return {"route": Route("answer")}
        try:
            return {"route": router.route(u.masked, u.search_query, s.get("history") or [])}
        except TypeError:                             # routers without the history argument (tests, older fakes)
            return {"route": router.route(u.masked, u.search_query)}

    def fixed_reply(s: State) -> dict:
        u, r = s["u"], s["route"]
        if u.guard:
            return {"answer": fixed(u.guard, u, status="guarded")}
        return {"answer": Answer(text=reply(r.name, u.language), status=r.name, search_query=u.search_query,
                                 follow_ups=examples(u.language) if r.name in ("greeting", "out_of_scope", "no_advice", "clarify") else [])}

    def search_node(s: State) -> dict:
        t0 = time.monotonic()
        found = searcher.search(s["u"].search_query, rank_query=s["u"].search_query, typed=s["u"].masked)
        return {"found": found, "sources": found.sources,
                "timings": {"search": ms(t0), **{f"search_{k}": v for k, v in found.timings_ms.items()}}}

    def not_found(s: State) -> dict:
        found = s["found"]
        near = found.sources if found.sources and found.best_similarity >= 0.5 else []
        return {"answer": fixed("not_found", s["u"], near, index_version=found.version)}

    def generate_node(s: State) -> dict:
        t0 = time.monotonic()
        attempts = s.get("attempts", 0)
        sources = within_budget(s["sources"]) if attempts == 0 else s["sources"]
        note = ""
        if s.get("looped"):
            note = ("\n\nIMPORTANT: your previous answer repeated the same items again and again. Write each item "
                    "ONCE. If the SOURCES list many items, group them and give a count instead of repeating them. "
                    "Keep the answer under 25 lines.")
        elif s.get("date_mixups"):
            from core.answering.answer import date_note
            note = ("\n\nIMPORTANT: the rates in your answer come from tables with DIFFERENT effective dates: "
                    + date_note(s["date_mixups"]) + ". Give each table's own effective date next to its rates - never "
                    "one date for all of them. Everything else can stay as it was.")
        elif s.get("bad"):                              # quote WHERE each figure was, so the model sees what to remove
            from core.answering.answer import context
            where = "; ".join(f"{b} in \"{context(s.get('draft', ''), b, 30)}\"" for b in s["bad"][:6])
            note = ("\n\nIMPORTANT: your previous answer contained things that are NOT in the SOURCES: " + where +
                    ". Remove each of those phrases (or replace them with what the SOURCES say). Do not add examples, "
                    "document names, form numbers, fees or steps that the SOURCES do not name.")
        try:
            res = generate(llm, s["u"], sources, model, extra_note=note)
        except Exception as e:                        # limit, timeout, outage: never crash the conversation
            return {"error": f"{type(e).__name__}: {str(e)[:160]}", "attempts": attempts + 1, "sources": sources,
                    "timings": {"generate": ms(t0)}}
        text, follow_ups = split_follow_ups(normalise_citations(res.text))
        return {"draft": text, "follow_ups": follow_ups, "model": res.model, "sources": sources,
                "attempts": attempts + 1, "error": "", "tokens_in": res.tokens_in, "tokens_out": res.tokens_out,
                "timings": {f"generate_{attempts + 1}": ms(t0)}}

    def verify_node(s: State) -> dict:
        u = s["u"]
        from core.answering.answer import looped
        if looped(s.get("draft", "")):                # checked first: a loop also hides real errors
            return {"bad": ["(repeated text)"], "looped": True, "notes": [f"repeated text (attempt {s['attempts']})"]}
        bad = unsupported(s.get("draft", ""), s["sources"], u.masked + " " + u.search_query)
        out = {"bad": bad, "looped": False, "date_mixups": []}
        if not bad and s.get("draft"):
            from core.answering.answer import date_mixups, date_note
            mix = date_mixups(s["draft"], s["sources"])
            if mix:                                   # figures right, dates merged: retry, then fixed in repair
                return {"bad": ["(table dates)"], "looped": False, "date_mixups": mix,
                        "notes": [f"table dates merged (attempt {s['attempts']}): {date_note(mix)}"]}
        if bad:
            from core.answering.answer import context
            seen = ", ".join(f"{b} in '{context(s.get('draft', ''), b)}'" for b in bad[:6])
            out["notes"] = [f"unsupported (attempt {s['attempts']}): {seen}"]
        elif not s.get("draft"):
            out["bad"], out["notes"] = ["(empty answer)"], ["empty answer"]
        return out

    def repair(s: State) -> dict:
        """Retry still unconfirmed: drop only the unconfirmed lines/rows and keep the confirmed, cited rest."""
        from core.answering.answer import collapse_repeats, looped, repaired, unsupported
        u = s["u"]
        if s.get("date_mixups"):                      # still one date for all: add each table's date in code
            from core.answering.answer import date_note
            text = s.get("draft", "").rstrip() + "\n\n**Effective dates:** " + date_note(s["date_mixups"]) + "."
            return {"repaired": True, "draft": text, "bad": [], "date_mixups": [],
                    "notes": ["repair: added each table's effective date"]}
        if s.get("looped"):                           # still looping after the retry: remove the repeats
            text = collapse_repeats(s.get("draft", ""))
            if not text or looped(text) or unsupported(text, s["sources"], u.masked + " " + u.search_query):
                return {"repaired": False, "notes": ["repair: repeated text could not be cleaned"]}
            return {"repaired": True, "draft": text, "bad": [], "looped": False,
                    "notes": ["repair: repeated items removed"]}
        text = repaired(s.get("draft", ""), s["sources"], u.masked + " " + u.search_query)
        if text is None:
            return {"repaired": False, "notes": ["repair: not enough confirmed content left"]}
        return {"repaired": True, "draft": text, "bad": [], "notes": ["repair: dropped unconfirmed lines"]}

    def unverified(s: State) -> dict:
        return {"answer": fixed("unverified", s["u"], s["sources"], index_version=s["found"].version)}

    def error_reply(s: State) -> dict:
        return {"answer": fixed("unavailable", s["u"], s["sources"], status="error", index_version=s["found"].version),
                "notes": [f"model error: {s['error']}"]}

    def finalize(s: State) -> dict:
        sources = s["sources"]
        text, used = renumber(s["draft"], len(sources), [x["url"] for x in sources])
        text = scrub(SOURCES_LINE.sub("", text)).strip()
        text = mask_pii(text, skip=OUTPUT_SKIP)[0]
        cards = [source_card(i + 1, sources[k - 1]) for i, k in enumerate(used)]
        notes = []
        if not cards:                                 # forgot to cite: its figures passed verify -> show top pages
            notes.append("no citations - top sources attached")
            top, seen = [], set()
            for src in sources:
                if src["url"] not in seen:
                    seen.add(src["url"])
                    top.append(src)
            cards = [source_card(n, x) for n, x in enumerate(top[:3], 1)]
        a = Answer(text=text, status="answered", sources=cards, follow_ups=s.get("follow_ups", []),
                   search_query=s["u"].search_query, model=s.get("model", ""), index_version=s["found"].version)
        return {"answer": a, "notes": notes}

    def wrap_up(s: State) -> dict:
        a, u, r = s["answer"], s["u"], s.get("route") or Route("answer")
        a.route = "guarded" if u.guard else r.name
        if not u.guard:
            cited = a.sources[0]["url"] if a.status == "answered" and a.sources else None
            a.actions = router.actions(r.name, cited) if router else []
        a.tokens_in, a.tokens_out = s.get("tokens_in", 0), s.get("tokens_out", 0)
        a.model = a.model or s.get("model", "")
        a.notes = list(s.get("notes", [])) + a.notes
        a.timings_ms = {**s.get("timings", {}), **a.timings_ms}
        return {"answer": a}

    # ---------- edges ----------
    def after_route(s: State) -> str:
        return "fixed_reply" if s["u"].guard or s["route"].fixed else "search"

    def after_search(s: State) -> str:
        return "generate" if enough_evidence(s["sources"]) else "not_found"

    def after_generate(s: State) -> str:
        if s.get("error"):
            return "error_reply" if s["attempts"] == 1 else "unverified"
        return "verify"

    def after_verify(s: State) -> str:
        if not s["bad"]:
            return "finalize"
        return "generate" if s["attempts"] < MAX_ATTEMPTS else "repair"

    def after_repair(s: State) -> str:
        return "finalize" if s.get("repaired") else "unverified"

    g = StateGraph(State)
    for name, fn in [("understand", understand_node), ("route", route_node), ("fixed_reply", fixed_reply),
                     ("search", search_node), ("not_found", not_found), ("generate", generate_node),
                     ("verify", verify_node), ("repair", repair), ("unverified", unverified), ("error_reply", error_reply),
                     ("finalize", finalize), ("wrap_up", wrap_up)]:
        g.add_node(name, fn)
    g.add_edge(START, "understand")
    g.add_edge("understand", "route")
    g.add_conditional_edges("route", after_route, ["fixed_reply", "search"])
    g.add_conditional_edges("search", after_search, ["generate", "not_found"])
    g.add_conditional_edges("generate", after_generate, ["verify", "error_reply", "unverified"])
    g.add_conditional_edges("verify", after_verify, ["finalize", "generate", "repair"])
    g.add_conditional_edges("repair", after_repair, ["finalize", "unverified"])
    for name in ("fixed_reply", "not_found", "unverified", "error_reply", "finalize"):
        g.add_edge(name, "wrap_up")
    g.add_edge("wrap_up", END)
    return g.compile()


def ms(t0: float) -> int:
    return round((time.monotonic() - t0) * 1000)


def initial_state(message: str = "", history: list[dict] | None = None, u=None) -> dict:
    return {"message": message, "history": history or [], "u": u, "attempts": 0,
            "tokens_in": 0, "tokens_out": 0, "notes": [], "timings": {}}


def run(graph, message: str = "", history: list[dict] | None = None, u=None) -> tuple:
    """Invoke the graph for one message -> (Understanding, Answer)."""
    t0 = time.monotonic()
    state = graph.invoke(initial_state(message, history, u))
    a = state["answer"]
    a.timings_ms["all"] = ms(t0)
    return state["u"], a


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mermaid", help="write the graph as a Mermaid diagram to this file")
    args = ap.parse_args(argv)
    graph = build(llm=None, searcher=None, router=None)
    text = graph.get_graph().draw_mermaid()
    if args.mermaid:
        from pathlib import Path
        Path(args.mermaid).parent.mkdir(parents=True, exist_ok=True)
        Path(args.mermaid).write_text(text, encoding="utf-8")
        print(f"Wrote {args.mermaid}")
    else:
        print(text)


if __name__ == "__main__":
    main()