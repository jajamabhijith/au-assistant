"""
One message through the whole assistant (Day 3): the LangGraph pipeline in core/assistant/graph.py
(understand -> route -> search -> generate -> verify -> finalize, with early exits and one bounded retry).
Used by the terminal (api/ask.py) and the HTTP API (api/app.py), so both behave exactly the same.
"""

from dataclasses import dataclass, field


@dataclass
class Assistant:
    settings: object
    llm: object
    searcher: object
    router: object
    graph: object = field(default=None, repr=False)

    def __post_init__(self):
        from core.assistant.graph import build
        if self.graph is None:
            self.graph = build(self.llm, self.searcher, self.router,
                               fast_model=getattr(self.settings, "llm_fast_model", None))

    @classmethod
    def create(cls, settings):
        from core.assistant.routing import Router
        from core.providers import make_llm
        from core.retrieval.search import Searcher
        return cls(settings, make_llm(settings), Searcher(settings), Router(settings))

    def ask(self, message: str, history: list[dict]):
        """-> (Understanding, Answer)"""
        from core.assistant.graph import run
        return run(self.graph, message, history)

    def ask_stream(self, message: str, history: list[dict]):
        """Yields ('step', node name) as each node finishes, then ('result', (Understanding, Answer)).
        The answer text is only sent at the end, AFTER the number/date check - unverified text is never shown."""
        import time

        from core.assistant.graph import initial_state
        t0, u, a = time.monotonic(), None, None
        for update in self.graph.stream(initial_state(message, history), stream_mode="updates"):
            for node, values in update.items():
                values = values or {}
                u = values.get("u", u)
                a = values.get("answer", a)
                yield "step", node
        a.timings_ms["all"] = round((time.monotonic() - t0) * 1000)
        yield "result", (u, a)