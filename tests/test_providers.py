from types import SimpleNamespace

import pytest

from core.providers.base import ProviderError, QuotaExhausted
from core.providers.gemini_embed import GeminiEmbedder
from core.providers.openai_compat import OpenAICompatibleLLM


class FakeChat:
    """Behaves like openai's client.chat.completions; scripted per key."""

    def __init__(self, key, script):
        self.key, self.script = key, script
        self.chat = SimpleNamespace(completions=self)

    def create(self, **kw):
        self.script["calls"].append((self.key, kw["model"]))
        action = self.script.get(self.key, "ok")
        if action == "429":
            raise RuntimeError("Error code: 429 - Rate limit reached ... tokens per minute (TPM)")
        if action == "daily":
            raise RuntimeError("Error code: 429 - Rate limit reached ... on tokens per day (TPD)")
        if action == "400":
            raise RuntimeError("Error code: 400 - bad request")
        text = "" if action == "empty" and kw.get("reasoning_effort") != "low" else f"answer from {self.key}"
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
                               usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5))


def llm(script, keys=("key-aaaa", "key-bbbb")):
    script.setdefault("calls", [])
    return OpenAICompatibleLLM(list(keys), "http://x", "big", "small", client_factory=lambda k: FakeChat(k, script))


MSG = [{"role": "user", "content": "hi"}]


def test_rate_limited_key_moves_to_next():
    s = {"key-aaaa": "429"}
    r = llm(s).chat(MSG)
    assert r.text == "answer from key-bbbb" and r.tokens_in == 10


def test_all_keys_daily_limit_raises_quota_exhausted():
    s = {"key-aaaa": "daily", "key-bbbb": "daily"}
    with pytest.raises(QuotaExhausted) as e:
        llm(s).chat(MSG)
    assert e.value.daily


def test_bad_request_falls_back_to_small_model_then_raises():
    s = {"key-aaaa": "400", "key-bbbb": "400"}
    with pytest.raises(ProviderError):
        llm(s).chat(MSG)
    assert {m for _, m in s["calls"]} == {"big", "small"}


def test_empty_answer_retried_with_low_reasoning():
    s = {"key-aaaa": "empty", "key-bbbb": "empty"}
    assert llm(s).chat(MSG).text.startswith("answer from")


class FakeGenai:
    def __init__(self, key, log):
        self.key, self.log = key, log
        self.models = self

    def embed_content(self, model, contents, config):
        self.log.append((self.key, len(contents)))
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[3.0, 4.0]) for _ in contents])


def test_embedder_batches_and_normalises():
    log = []
    e = GeminiEmbedder(["g-1111", "g-2222"], dim=2, batch=20, client_factory=lambda k: FakeGenai(k, log))
    vecs = e.embed([f"text {i}" for i in range(45)], "passage")
    assert len(vecs) == 45 and vecs[0] == [0.6, 0.8]
    assert [n for _, n in log] == [20, 20, 5] and {k for k, _ in log} == {"g-1111", "g-2222"}


def test_main_model_rate_limited_everywhere_falls_back_without_waiting():
    s = {"calls": []}
    model_limited = {"big"}

    class PerModel(FakeChat):
        def create(self, **kw):
            if kw["model"] in model_limited:
                self.script["calls"].append((self.key, kw["model"]))
                raise RuntimeError("Error code: 429 - Rate limit reached ... tokens per minute (TPM)")
            return super().create(**kw)

    client = OpenAICompatibleLLM(["key-aaaa", "key-bbbb"], "http://x", "big", "small",
                                 client_factory=lambda k: PerModel(k, s))
    r = client.chat(MSG)
    assert r.model == "small" and r.text.startswith("answer from")
    assert client.pools["small"] is not client.pools["big"]          # small model's keys were not marked resting