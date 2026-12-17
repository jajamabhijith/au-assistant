import json
import uuid
from types import SimpleNamespace

from fastapi.testclient import TestClient

from api.app import create_app
from api.support import MemoryCache, MemoryLimiter, cache_key, code_version
from core.answering.answer import Answer
from core.assistant.understand import understand

SETTINGS = SimpleNamespace(log_level="WARNING", env="test", redis_url="", allowed_origins=["http://localhost:8080"],
                           groq_api_keys=["k"], gemini_api_keys=["k"])


class FakeAssistant:
    def __init__(self):
        self.calls = 0
        self.searcher = SimpleNamespace(current_version=lambda: 8)

    def _answer(self, message, history):
        self.calls += 1
        u = understand(message, history, None)
        return u, Answer(text="The Zenith+ annual fee is ₹4,999 + GST [1].", status="answered", route="answer",
                         search_query=u.search_query, index_version=8,
                         sources=[{"n": 1, "title": "Zenith+", "url": "https://www.au.bank.in/z", "date": "2026-12-07",
                                   "date_kind": "checked"}], follow_ups=["Lounge access?"])

    def ask(self, message, history):
        return self._answer(message, history)

    def ask_stream(self, message, history):
        for node in ("understand", "route", "search", "generate", "verify", "finalize", "wrap_up"):
            yield "step", node
        yield "result", self._answer(message, history)


class FakeStore:
    def __init__(self):
        self.sessions, self.saved = {}, []

    def start(self, channel):
        sid = str(uuid.uuid4())
        self.sessions[sid] = []
        return sid

    def exists(self, sid):
        return sid in self.sessions

    def history(self, sid):
        return self.sessions[sid]

    def save_turn(self, sid, u, a, ms):
        self.sessions[sid] += [{"role": "user", "content": u.masked}, {"role": "assistant", "content": a.text}]
        self.saved.append((u.masked, a.status))
        return len(self.saved)


def client(limiter=None):
    bot, store = FakeAssistant(), FakeStore()
    app = create_app(SETTINGS, bot, store, MemoryCache(), limiter or MemoryLimiter(per_minute=100, burst_10s=100))
    return TestClient(app), bot, store


def test_chat_session_cache_and_masking():
    c, bot, store = client()
    with c:
        r = c.post("/v1/chat", json={"message": "What is the Zenith+ annual fee?"})
        body = r.json()
        assert r.status_code == 200 and body["status"] == "answered" and body["sources"][0]["n"] == 1
        assert r.headers["X-Request-ID"] and body["cached"] is False
        r2 = c.post("/v1/chat", json={"message": "what is the zenith+ annual fee"})        # new chat, same question
        assert r2.json()["cached"] is True and bot.calls == 1
        r3 = c.post("/v1/chat", json={"message": "and the joining fee?", "session_id": body["session_id"]})
        assert r3.json()["session_id"] == body["session_id"] and bot.calls == 2           # follow-ups not cached
        c.post("/v1/chat", json={"message": "card 4111 1111 1111 1111 lost"})
        assert all("4111" not in m for m, _ in store.saved)


def test_stream_sends_steps_then_verified_answer():
    c, _, _ = client()
    with c, c.stream("POST", "/v1/chat/stream", json={"message": "Zenith+ fee?"}) as r:
        events = [line.split(": ", 1)[1] for line in r.iter_lines() if line.startswith("event: ")]
    assert events[0] == "session" and events[-2:] == ["answer", "done"]
    assert "step" in events and events.index("answer") > max(i for i, e in enumerate(events) if e == "step")


def test_rate_limit_and_validation():
    c, _, _ = client(MemoryLimiter(per_minute=2, burst_10s=10))
    with c:
        assert c.post("/v1/chat", json={"message": ""}).status_code == 422
        codes = [c.post("/v1/chat", json={"message": f"q{i}?"}).status_code for i in range(3)]
        assert codes == [200, 200, 429]
        big = c.post("/v1/chat", content=json.dumps({"message": "x" * 20000}), headers={"Content-Type": "application/json"})
        assert big.status_code == 413


def test_health_ready_and_docs():
    c, _, _ = client()
    with c:
        assert c.get("/health").json() == {"status": "ok"}
        assert c.get("/ready").json()["ready"] is True
        assert "/v1/chat/stream" in c.get("/openapi.json").json()["paths"]


def test_cache_key_ignores_case_and_punctuation():
    assert cache_key(8, "english", "FD rates?") == cache_key(8, "english", "  fd   rates ") != cache_key(9, "english", "FD rates")


def test_cache_key_changes_with_the_answer_code():
    assert cache_key(8, "english", "FD rates", code="aaa") != cache_key(8, "english", "FD rates", code="bbb")
    assert len(code_version()) == 12 and cache_key(8, "english", "FD rates") == cache_key(8, "english", "FD rates")


def test_widget_config_per_language():
    import re
    c = client()[0]
    c.__enter__()
    for lang in ("english", "hindi", "hinglish"):
        r = c.get("/v1/config", params={"language": lang})
        assert r.status_code == 200 and "max-age" in r.headers["cache-control"]
        cfg = r.json()
        assert cfg["language"] == lang and len(cfg["suggested"]) >= 3 and cfg["limits"]["max_chars"] == 1500
        assert set(cfg["strings"]["steps"]) >= {"search", "generate", "verify"}
        for j in cfg["journeys"]:
            slots = {s["slot"] for s in j["steps"]}
            assert set(re.findall(r"\{(\w+)\}", j["ask"])) == slots          # every placeholder has a step
            assert all(len(s["options"]) >= 2 for s in j["steps"])
    assert c.get("/v1/config", params={"language": "tamil"}).status_code == 422


def test_widget_and_demo_are_served():
    c = client()[0]
    c.__enter__()
    js = c.get("/widget/au-assistant.js")
    assert js.status_code == 200 and js.headers["content-type"].startswith("text/javascript")
    page = c.get("/demo/")
    assert page.status_code == 200 and "<au-assistant" in page.text