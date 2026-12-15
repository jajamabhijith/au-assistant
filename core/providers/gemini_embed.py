"""Embeddings through Gemini, with a key pool, batching and pacing for free-tier limits."""

import math
import time

from core.providers.keypool import KeyPool
from core.providers.retry import call_with_keys

TASK = {"query": "RETRIEVAL_QUERY", "passage": "RETRIEVAL_DOCUMENT"}


class GeminiEmbedder:
    def __init__(self, keys: list[str], model: str = "gemini-embedding-001", dim: int = 768,
                 batch: int = 20, pause_s: float = 0.0, client_factory=None, sleep=time.sleep):
        self.pool = KeyPool("gemini", keys)
        self.model_id, self.dim, self.batch, self.pause_s, self._sleep = model, dim, batch, pause_s, sleep
        self._clients: dict[str, object] = {}
        self._factory = client_factory or self._genai_client

    @staticmethod
    def _genai_client(key: str):
        from google import genai  # imported only when used
        return genai.Client(api_key=key)

    def _client(self, key: str):
        if key not in self._clients:
            self._clients[key] = self._factory(key)
        return self._clients[key]

    def _call(self, key, texts, task):
        try:
            from google.genai import types
            config = types.EmbedContentConfig(task_type=task, output_dimensionality=self.dim)
        except ImportError:                              # tests with a fake client
            config = {"task_type": task, "output_dimensionality": self.dim}
        r = self._client(key).models.embed_content(model=self.model_id, contents=texts, config=config)
        return [list(e.values) for e in r.embeddings]

    def embed(self, texts, kind):
        task, out = TASK[kind], []
        for n, start in enumerate(range(0, len(texts), self.batch)):
            if n and self.pause_s:
                self._sleep(self.pause_s)               # free tier counts every text; pace big jobs
            part = texts[start:start + self.batch]
            out += call_with_keys(self.pool, lambda key, p=part: self._call(key, p, task), "embed")
        return [_normalise(v) for v in out]


def _normalise(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]
