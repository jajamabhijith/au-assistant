from types import SimpleNamespace

from fastapi.testclient import TestClient

from api.app import create_app
from api.support import MemoryCache, MemoryLimiter
from core.providers.whisper_groq import PROMPT, GroqWhisper
from tests.test_api import SETTINGS, FakeAssistant, FakeStore

AUDIO = b"\x1aE\xdf\xa3" + b"\x00" * 4000          # webm-ish bytes; the fake STT doesn't decode them


class FakeSTT:
    def __init__(self, text="What is the FD rate for 18 months?", fail=False):
        self.text, self.fail, self.calls = text, fail, []

    def transcribe(self, audio, mime, language_hint=None):
        self.calls.append((len(audio), mime, language_hint))
        if self.fail:
            raise RuntimeError("provider down")
        return self.text


def app(stt):
    return TestClient(create_app(SETTINGS, FakeAssistant(), FakeStore(), MemoryCache(),
                                 MemoryLimiter(per_minute=100, burst_10s=100), stt=stt))


def test_transcribe_returns_text_and_never_logs_it():
    stt = FakeSTT()
    with app(stt) as c:
        r = c.post("/v1/voice/transcribe?language=hindi", content=AUDIO, headers={"Content-Type": "audio/webm;codecs=opus"})
        assert r.status_code == 200 and r.json() == {"text": "What is the FD rate for 18 months?"}
        assert stt.calls == [(len(AUDIO), "audio/webm", "hindi")]
        assert c.get("/v1/config").json()["features"]["voice"] is True


def test_transcribe_rejects_bad_input():
    with app(FakeSTT()) as c:
        assert c.post("/v1/voice/transcribe", content=AUDIO, headers={"Content-Type": "video/mp4"}).status_code == 415
        assert c.post("/v1/voice/transcribe", content=b"x" * 10, headers={"Content-Type": "audio/ogg"}).status_code == 400
        big = b"x" * 2_000_100
        assert c.post("/v1/voice/transcribe", content=big, headers={"Content-Type": "audio/ogg"}).status_code == 413


def test_provider_failure_and_no_voice():
    with app(FakeSTT(fail=True)) as c:
        r = c.post("/v1/voice/transcribe", content=AUDIO, headers={"Content-Type": "audio/webm"})
        assert r.status_code == 502 and "type" in r.json()["error"]
    no_voice = SimpleNamespace(**{**vars(SETTINGS), "stt_provider": "off"})
    with TestClient(create_app(no_voice, FakeAssistant(), FakeStore(), MemoryCache(),
                               MemoryLimiter(per_minute=100, burst_10s=100))) as c:
        assert c.post("/v1/voice/transcribe", content=AUDIO, headers={"Content-Type": "audio/webm"}).status_code == 503
        assert c.get("/v1/config").json()["features"]["voice"] is False


def test_whisper_request_shape():
    seen = {}

    class Client:
        class audio:
            class transcriptions:
                @staticmethod
                def create(**kw):
                    seen.update(kw)
                    return SimpleNamespace(text="  RTGS charges kitna hai  ")
    w = GroqWhisper(["gsk_test1"], "https://api.groq.com/openai/v1", client_factory=lambda key: Client)
    assert w.transcribe(AUDIO, "audio/ogg;codecs=opus", "hinglish") == "RTGS charges kitna hai"
    assert seen["file"][0] == "question.ogg" and seen["file"][2] == "audio/ogg" and "language" not in seen
    assert seen["prompt"] == PROMPT and seen["model"] == "whisper-large-v3-turbo"
    w.transcribe(AUDIO, "audio/webm", "hindi")
    assert seen["language"] == "hi"


def test_real_sized_recording_passes_the_body_limit():
    with app(FakeSTT()) as c:                    # ~5 s of opus is 40-80 KB: above the 16 KB JSON limit
        r = c.post("/v1/voice/transcribe", content=b"\x1aE\xdf\xa3" + b"\x00" * 60_000, headers={"Content-Type": "audio/webm"})
        assert r.status_code == 200
        assert c.post("/v1/chat", content=b"{" + b" " * 20_000 + b"}", headers={"Content-Type": "application/json"}).status_code == 413