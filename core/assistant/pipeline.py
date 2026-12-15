"""
One message through the whole assistant (Day 3): the LangGraph pipeline in core/graph.py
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
        from core.providers import make_llm
        from core.assistant.routing import Router
        from core.retrieval.search import Searcher
        return cls(settings, make_llm(settings), Searcher(settings), Router(settings))

    def ask(self, message: str, history: list[dict]):
        """-> (Understanding, Answer)"""
        from core.assistant.graph import run
        return run(self.graph, message, history)