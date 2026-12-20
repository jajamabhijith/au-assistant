"""Build providers from settings. Adding Bedrock/Textract/Transcribe = a new branch here, nothing else changes."""

from core.config import Settings
from core.providers.base import LLM, OCR, Candidate, Embedder, LLMResult, ProviderError, QuotaExhausted, SearchIndex, SpeechToText

__all__ = ["LLM", "OCR", "Candidate", "Embedder", "LLMResult", "ProviderError", "QuotaExhausted", "SearchIndex",
           "SpeechToText", "make_llm", "make_embedder", "make_speech", "make_ocr"]


def stub_allowed(s: Settings, what: str) -> None:
    if s.env == "prod":
        raise ProviderError(f"{what} provider 'stub' is for load tests only - refused with APP_ENV=prod")


def make_llm(s: Settings) -> LLM:
    if s.llm_provider == "stub":
        stub_allowed(s, "LLM")
        from core.providers.stub import StubLLM
        return StubLLM()
    if s.llm_provider in ("groq", "openai"):
        from core.providers.openai_compat import OpenAICompatibleLLM
        if not s.groq_api_keys:
            raise ProviderError("LLM: no API keys configured (GROQ_API_KEYS)")
        return OpenAICompatibleLLM(s.groq_api_keys, s.llm_base_url, s.llm_model, s.llm_fast_model,
                                   timeout_s=s.request_timeout_s, provider=s.llm_provider)
    if s.llm_provider == "bedrock":
        from core.providers.bedrock import BedrockLLM
        return BedrockLLM(s.aws_region, s.llm_model, s.llm_fast_model, timeout_s=s.request_timeout_s)
    raise ProviderError(f"LLM provider '{s.llm_provider}' is not known (groq | openai | bedrock | stub)")


def make_embedder(s: Settings, pace: bool = False) -> Embedder:
    if s.embed_provider == "stub":
        stub_allowed(s, "Embedding")
        from core.providers.stub import StubEmbedder
        return StubEmbedder(s.embed_dim)
    if s.embed_provider == "gemini":
        from core.providers.gemini_embed import GeminiEmbedder
        if not s.gemini_api_keys:
            raise ProviderError("Embeddings: no API keys configured (GEMINI_API_KEYS)")
        # pace=True for bulk indexing: ~75 texts/min per key on the free tier
        return GeminiEmbedder(s.gemini_api_keys, s.embed_model, s.embed_dim,
                              pause_s=16.0 / max(len(s.gemini_api_keys), 1) if pace else 0.0)
    if s.embed_provider == "bedrock":
        from core.providers.bedrock import BedrockEmbedder
        return BedrockEmbedder(s.aws_region, s.embed_model, s.embed_dim)
    raise ProviderError(f"Embedding provider '{s.embed_provider}' is not known (gemini | bedrock | stub)")


class FallbackSpeech:
    """Speech to text through several providers in order: the first that returns gives the text (Dec 20: Gemini first,
    then Groq Whisper). If all fail, the API answers 502 and the widget
    switches to the browser's own recognition."""

    def __init__(self, providers: list):
        self.providers = providers

    def transcribe(self, audio: bytes, mime_type: str, language_hint: str | None = None) -> str:
        errors = []
        for p in self.providers:
            try:
                return p.transcribe(audio, mime_type, language_hint)
            except Exception as e:                      # quota, refused key, timeout, unsupported audio ...
                errors.append(f"{type(p).__name__}: {str(e)[-180:]}")     # the end holds the reason
        raise ProviderError("speech: every provider failed - " + " | ".join(errors))


def one_speech(name: str, s: Settings):
    if name == "groq":
        from core.providers.whisper_groq import GroqWhisper
        if not s.groq_api_keys:
            return None
        model = s.stt_model if not s.stt_model.startswith("gemini") else "whisper-large-v3-turbo"
        return GroqWhisper(s.groq_api_keys, s.llm_base_url if "groq" in s.llm_base_url else "https://api.groq.com/openai/v1",
                           model, timeout_s=s.request_timeout_s)
    if name == "gemini":
        from core.providers.gemini_speech import GeminiSpeech
        if not s.gemini_api_keys:
            return None
        return GeminiSpeech(s.gemini_api_keys, s.stt_model if s.stt_model.startswith("gemini") else "gemini-3.5-flash-lite")
    raise ProviderError(f"Speech provider '{name}' is not known (groq | gemini | off)")


def make_speech(s: Settings) -> SpeechToText | None:
    """STT_PROVIDER: one provider or a list in fallback order ('gemini,groq', the default). None = no server
    speech-to-text (the widget then uses the browser's own recognition, if any)."""
    names = [n.strip() for n in (s.stt_provider or "").split(",") if n.strip() and n.strip() not in ("off", "browser")]
    providers = [p for p in (one_speech(n, s) for n in names) if p is not None]
    if not providers:
        return None
    return providers[0] if len(providers) == 1 else FallbackSpeech(providers)


def make_ocr(s: Settings) -> OCR:
    if s.ocr_provider == "tesseract":
        from core.providers.ocr_tesseract import TesseractOCR
        return TesseractOCR(s.tesseract_cmd)
    if s.ocr_provider == "textract":
        from core.providers.bedrock import TextractOCR
        return TextractOCR(s.aws_region)
    raise ProviderError(f"OCR provider '{s.ocr_provider}' is not known (tesseract | textract)")