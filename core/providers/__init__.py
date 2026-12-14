"""Build providers from settings. Adding Bedrock/Textract/Transcribe = a new branch here, nothing else changes."""

from core.config import Settings
from core.providers.base import LLM, OCR, Candidate, Embedder, LLMResult, ProviderError, QuotaExhausted, SearchIndex, SpeechToText

__all__ = ["LLM", "OCR", "Candidate", "Embedder", "LLMResult", "ProviderError", "QuotaExhausted", "SearchIndex",
           "SpeechToText", "make_llm", "make_embedder", "make_speech", "make_ocr"]


def make_llm(s: Settings) -> LLM:
    if s.llm_provider in ("groq", "openai"):
        from core.providers.openai_compat import OpenAICompatibleLLM
        if not s.groq_api_keys:
            raise ProviderError("LLM: no API keys configured (GROQ_API_KEYS)")
        return OpenAICompatibleLLM(s.groq_api_keys, s.llm_base_url, s.llm_model, s.llm_fast_model,
                                   timeout_s=s.request_timeout_s, provider=s.llm_provider)
    raise ProviderError(f"LLM provider '{s.llm_provider}' is not available yet (bedrock: added with sandbox access)")


def make_embedder(s: Settings, pace: bool = False) -> Embedder:
    if s.embed_provider == "gemini":
        from core.providers.gemini_embed import GeminiEmbedder
        if not s.gemini_api_keys:
            raise ProviderError("Embeddings: no API keys configured (GEMINI_API_KEYS)")
        # pace=True for bulk indexing: ~75 texts/min per key on the free tier
        return GeminiEmbedder(s.gemini_api_keys, s.embed_model, s.embed_dim,
                              pause_s=16.0 / max(len(s.gemini_api_keys), 1) if pace else 0.0)
    raise ProviderError(f"Embedding provider '{s.embed_provider}' is not available yet")


def make_speech(s: Settings) -> SpeechToText:
    raise ProviderError("Speech-to-text is added on Day 5 (Groq Whisper locally, Amazon Transcribe in the finals)")


def make_ocr(s: Settings) -> OCR:
    if s.ocr_provider == "tesseract":
        from core.providers.ocr_tesseract import TesseractOCR
        return TesseractOCR(s.tesseract_cmd)
    raise ProviderError(f"OCR provider '{s.ocr_provider}' is not available yet (textract: added with sandbox access)")