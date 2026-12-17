"""LLM through any OpenAI-compatible API (Groq today; OpenAI in the finals), with a key pool PER MODEL.

Groq's limits are per key AND per model: a key that hit the 120b model's tokens-per-minute can still call the 20b
model. So each model has its own pool. When every key is resting for the main model, the answer goes to the fallback
model at once instead of waiting a minute - the API would time out first (Dec 17: 4 of 28 timed out at 45 s)."""

import time

from core.providers.base import LLMResult, ProviderError
from core.providers.keypool import KeyPool
from core.providers.retry import call_with_keys

FALLBACK_WAIT_S = 30.0   # last model in line: wait at most this long for a free key (the API's answer timeout is 45 s)


class OpenAICompatibleLLM:
    def __init__(self, keys: list[str], base_url: str, model: str, fallback_model: str | None = None,
                 timeout_s: float = 60.0, client_factory=None, provider: str = "groq"):
        self.keys, self.provider = list(keys), provider
        self.pools: dict[str, KeyPool] = {}
        self.pool = self._pool(model)                    # main model's pool (kept for callers that read it)
        self.base_url, self.model, self.fallback_model, self.timeout_s = base_url, model, fallback_model, timeout_s
        self._clients: dict[str, object] = {}
        self._factory = client_factory or self._openai_client

    def _openai_client(self, key: str):
        from openai import OpenAI  # imported only when used
        return OpenAI(api_key=key, base_url=self.base_url, timeout=self.timeout_s, max_retries=0)

    def _pool(self, model: str) -> KeyPool:
        if model not in self.pools:
            self.pools[model] = KeyPool(f"{self.provider}:{model}", self.keys)
        return self.pools[model]

    def _client(self, key: str):
        if key not in self._clients:
            self._clients[key] = self._factory(key)
        return self._clients[key]

    def _once(self, messages, model, max_tokens, temperature, json_mode, reasoning) -> LLMResult:
        extra = {}
        if json_mode:
            extra["response_format"] = {"type": "json_object"}
        if reasoning:
            extra["reasoning_effort"] = reasoning
        t0 = time.monotonic()
        # main model with a fallback: don't wait for a key (fall back now); otherwise wait up to FALLBACK_WAIT_S
        has_fallback = bool(self.fallback_model) and model != self.fallback_model
        r = call_with_keys(self._pool(model), lambda key: self._client(key).chat.completions.create(
            model=model, messages=messages, max_tokens=max_tokens, temperature=temperature, **extra), f"llm {model}",
            max_wait_s=0.0 if has_fallback else FALLBACK_WAIT_S)
        u = getattr(r, "usage", None)
        return LLMResult(text=(r.choices[0].message.content or "").strip(), model=model,
                         tokens_in=getattr(u, "prompt_tokens", 0) or 0, tokens_out=getattr(u, "completion_tokens", 0) or 0,
                         latency_ms=int((time.monotonic() - t0) * 1000))

    def chat(self, messages, *, model=None, max_tokens=1500, temperature=0.1, json_mode=False, reasoning=None) -> LLMResult:
        model = model or self.model
        try:
            res = self._once(messages, model, max_tokens, temperature, json_mode, reasoning)
        except ProviderError:
            if not self.fallback_model or model == self.fallback_model:
                raise
            res = self._once(messages, self.fallback_model, max_tokens, temperature, json_mode, reasoning)
        if not res.text and not json_mode:
            # reasoning models can spend the whole budget thinking (seen with wide rate tables): once more,
            # with more room and less thinking
            res = self._once(messages, res.model, max(max_tokens, 4000), temperature, json_mode, "low")
        return res