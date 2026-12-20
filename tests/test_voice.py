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


def test_gemini_speech_transcribes_with_language_instruction():
    from types import SimpleNamespace

    import pytest
    pytest.importorskip("google.genai")

    from core.providers.gemini_speech import GeminiSpeech
    seen = {}

    class Models:
        def generate_content(self, model, contents, config):
            seen.update(model=model, contents=contents)
            return SimpleNamespace(text='"FD par kitna byaj milta hai"\n')

    stt = GeminiSpeech(["k1"], client_factory=lambda key: SimpleNamespace(models=Models()))
    assert stt.transcribe(b"audio", "audio/webm;codecs=opus", "hinglish") == "FD par kitna byaj milta hai"
    assert seen["model"] == "gemini-3.5-flash-lite"
    assert seen["contents"][0].inline_data.mime_type == "audio/webm" and "Latin script" in seen["contents"][1]


def test_make_speech_gemini_and_fallback_chain():
    from types import SimpleNamespace

    import pytest

    from core.providers import FallbackSpeech, ProviderError, make_speech
    from core.providers.gemini_speech import GeminiSpeech
    base = dict(stt_model="whisper-large-v3-turbo", llm_base_url="https://api.groq.com/openai/v1", request_timeout_s=30)
    s = SimpleNamespace(stt_provider="gemini", gemini_api_keys=["k"], groq_api_keys=[], **base)
    assert isinstance(make_speech(s), GeminiSpeech) and make_speech(s).model == "gemini-3.5-flash-lite"
    both = make_speech(SimpleNamespace(stt_provider="gemini,groq", gemini_api_keys=["k"], groq_api_keys=["g"], **base))
    assert isinstance(both, FallbackSpeech) and [type(p).__name__ for p in both.providers] == ["GeminiSpeech", "GroqWhisper"]
    only = make_speech(SimpleNamespace(stt_provider="gemini,groq", gemini_api_keys=["k"], groq_api_keys=[], **base))
    assert isinstance(only, GeminiSpeech)                                   # a provider without keys is left out
    assert make_speech(SimpleNamespace(stt_provider="off", gemini_api_keys=["k"], groq_api_keys=["g"], **base)) is None

    class Bad:
        def transcribe(self, *a):
            raise RuntimeError("quota")

    class Good:
        def transcribe(self, *a):
            return "fd rates"

    assert FallbackSpeech([Bad(), Good()]).transcribe(b"a", "audio/webm") == "fd rates"
    with pytest.raises(ProviderError):
        FallbackSpeech([Bad(), Bad()]).transcribe(b"a", "audio/webm")