import asyncio
import socket
import threading
import time
from types import SimpleNamespace

import pytest
import uvicorn

from api.app import create_app
from api.support import MemoryCache, MemoryLimiter
from eval import load
from tests.test_api import SETTINGS, FakeAssistant, FakeStore


def test_pct_and_summary():
    assert load.pct([], 95) == 0.0
    assert load.pct([100, 200, 300, 400], 50) == 250
    rows = [{"ms": 100, "code": 200, "status": "answered", "cached": False}] * 98 + \
           [{"ms": 9000, "code": 200, "status": "answered", "cached": True},
            {"ms": 50, "code": 503, "status": "http_error", "cached": False}]
    s = load.summarise(10, rows, 10.0)
    assert s["requests"] == 100 and s["errors"] == 1 and s["error_rate"] == 0.01
    assert s["cache_hits"] == 1 and s["p50_ms"] == 100 and s["meets_target"]
    assert not load.summarise(10, [{"ms": 6000, "code": 200, "status": "a", "cached": False}], 1)["meets_target"]


def test_questions_skip_follow_ups(tmp_path):
    p = tmp_path / "b.json"
    p.write_text('[{"question": "FD rates?"}, {"question": "and for seniors?", "conv": [{"q": "x"}]}]')
    assert load.questions(p) == ["FD rates?"]


def test_stub_refused_in_prod():
    from core.providers import ProviderError, make_llm
    with pytest.raises(ProviderError):
        make_llm(SimpleNamespace(env="prod", llm_provider="stub"))


def test_stub_embedder_is_unit_and_deterministic():
    from core.providers.stub import StubEmbedder
    e = StubEmbedder(16, delay_ms=0)
    a, b = e.embed(["fd rates", "fd rates"])
    assert a == b and abs(sum(x * x for x in a) - 1) < 1e-9


def test_level_against_a_live_server():
    app = create_app(SETTINGS, FakeAssistant(), FakeStore(), MemoryCache(), MemoryLimiter(per_minute=10_000,
                                                                                          burst_10s=10_000))
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="error"))
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    for _ in range(50):
        if server.started:
            break
        time.sleep(0.1)
    try:
        r = asyncio.run(load.level(f"http://127.0.0.1:{port}", 5, 1.5, ["FD rates?", "Zenith fee?"], (0.05, 0.1),
                                   10, seed=1))
        assert r["ok"] > 5 and r["errors"] == 0 and r["meets_target"]
        assert r["cache_hits"] > 0                     # repeated questions come from the answer cache
        md = load.report([r], {"when": "now", "duration": 1.5, "think": (0.05, 0.1), "stub_llm_ms": "900",
                               "stub_embed_ms": "120"})
        assert "Highest level within target: 5 users" in md
    finally:
        server.should_exit = True
        t.join(5)


def test_answer_threads(monkeypatch):
    from api.app import answer_threads
    monkeypatch.delenv("ANSWER_THREADS", raising=False)
    assert answer_threads() == 64
    for raw, want in (("16", 16), ("1", 4), ("9999", 256), ("x", 64)):
        monkeypatch.setenv("ANSWER_THREADS", raw)
        assert answer_threads() == want