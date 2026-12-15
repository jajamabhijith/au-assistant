"""LLM through any OpenAI-compatible API (Groq today; OpenAI in the finals), with a key pool."""

import time

from core.providers.keypool import KeyPool
from core.providers.base import LLMResult, ProviderError
from core.providers.retry import call_with_keys


class OpenAICompatibleLLM:
    def __init__(self, keys: list[str], base_url: str, model: str, fallback_model: str | None = None,
                 timeout_s: float = 60.0, client_factory=None, provider: str = "groq"):
        self.pool = KeyPool(provider, keys)
        self.base_url, self.model, self.fallback_model, self.timeout_s = base_url, model, fallback_model, timeout_s
        self._clients: dict[str, object] = {}
        self._factory = client_factory or self._openai_client

    def _openai_client(self, key: str):
        from openai import OpenAI  # imported only when used
        return OpenAI(api_key=key, base_url=self.base_url, timeout=self.timeout_s, max_retries=0)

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
        r = call_with_keys(self.pool, lambda key: self._client(key).chat.completions.create(
            model=model, messages=messages, max_tokens=max_tokens, temperature=temperature, **extra), f"llm {model}")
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
