"""
Stub providers for the LOAD TEST only (Dec 19): no external calls, a fixed delay like the real services, so the load
test measures OUR system (API, sessions, cache, search on the real pgvector index, database) and not Groq / Gemini.

    LLM_PROVIDER=stub  EMBED_PROVIDER=stub     (refused when APP_ENV=prod)
    STUB_LLM_MS=900  STUB_EMBED_MS=120          delays that imitate the real providers' median latency
"""

import hashlib
import json
import math
import os
import random
import time

from core.providers.base import LLMResult


class StubLLM:
    def __init__(self, delay_ms: int | None = None):
        self.delay = (delay_ms if delay_ms is not None else int(os.environ.get("STUB_LLM_MS", "900"))) / 1000

    def chat(self, messages, *, model=None, max_tokens=1500, temperature=0.1, json_mode=False, reasoning=None):
        time.sleep(self.delay * (0.25 if json_mode else random.uniform(0.8, 1.2)))
        if json_mode:                                  # the rewrite step
            q = messages[-1]["content"][-300:]
            return LLMResult(json.dumps({"query": q, "rewritten": False}), "stub-fast", 300, 40)
        return LLMResult("This is a load-test answer from the AU Bank website [S1].", "stub", 4500, 120)


class StubEmbedder:
    """Deterministic unit vectors from the text's hash: the pgvector search still runs over the real index."""

    def __init__(self, dim: int = 768, delay_ms: int | None = None):
        self.dim = dim
        self.delay = (delay_ms if delay_ms is not None else int(os.environ.get("STUB_EMBED_MS", "120"))) / 1000

    def embed(self, texts, kind="query"):
        time.sleep(self.delay)
        out = []
        for t in texts:
            rnd = random.Random(int(hashlib.sha256(t.encode("utf-8")).hexdigest()[:16], 16))
            v = [rnd.gauss(0, 1) for _ in range(self.dim)]
            norm = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / norm for x in v])
        return out