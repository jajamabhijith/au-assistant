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


def make_speech(s: Settings) -> SpeechToText | None:
    """None = no server speech-to-text (the widget then uses the browser's own recognition, if any)."""
    if s.stt_provider in ("", "off", "browser"):
        return None
    if s.stt_provider == "groq":
        from core.providers.whisper_groq import GroqWhisper
        if not s.groq_api_keys:
            return None
        return GroqWhisper(s.groq_api_keys, s.llm_base_url if "groq" in s.llm_base_url else "https://api.groq.com/openai/v1",
                           s.stt_model, timeout_s=s.request_timeout_s)
    raise ProviderError(f"Speech provider '{s.stt_provider}' is not available yet (transcribe: added with sandbox access)")


def make_ocr(s: Settings) -> OCR:
    if s.ocr_provider == "tesseract":
        from core.providers.ocr_tesseract import TesseractOCR
        return TesseractOCR(s.tesseract_cmd)
    if s.ocr_provider == "textract":
        from core.providers.bedrock import TextractOCR
        return TextractOCR(s.aws_region)
    raise ProviderError(f"OCR provider '{s.ocr_provider}' is not known (tesseract | textract)")