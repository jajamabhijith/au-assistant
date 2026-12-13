"""
Provider interfaces. The app only talks to these; concrete providers are chosen by settings, so the same code
runs on Groq + Gemini today and on AWS Bedrock (models), Textract (OCR) and Transcribe (speech) in the finals.
"""

from dataclasses import dataclass, field
from typing import Literal, Protocol, runtime_checkable


class ProviderError(RuntimeError):
    """A provider failed after retries (or is not configured). Callers turn this into a friendly answer."""


class QuotaExhausted(ProviderError):
    """Every key hit its limit; `wait_s` says when one is free again (daily=True: not today)."""

    def __init__(self, message: str, wait_s: float = 0.0, daily: bool = False):
        super().__init__(message)
        self.wait_s, self.daily = wait_s, daily


# ---------- LLM ----------
@dataclass
class LLMResult:
    text: str
    model: str
    tokens_in: int = 0
    tokens_out: int = 0
    latency_ms: int = 0


@runtime_checkable
class LLM(Protocol):
    def chat(self, messages: list[dict], *, model: str | None = None, max_tokens: int = 1500,
             temperature: float = 0.1, json_mode: bool = False, reasoning: str | None = None) -> LLMResult: ...


# ---------- Embeddings ----------
EmbedKind = Literal["query", "passage"]


@runtime_checkable
class Embedder(Protocol):
    model_id: str          # stored with every vector; a different model means a new index version
    dim: int

    def embed(self, texts: list[str], kind: EmbedKind) -> list[list[float]]: ...


# ---------- Speech (voice input, brief Task 3) ----------
@runtime_checkable
class SpeechToText(Protocol):
    def transcribe(self, audio: bytes, mime_type: str, language_hint: str | None = None) -> str: ...


# ---------- OCR (scanned fee-schedule PDFs) ----------
@runtime_checkable
class OCR(Protocol):
    def pdf_to_text(self, pdf: bytes) -> str: ...


# ---------- Search index ----------
@dataclass
class Candidate:
    chunk_id: int
    chunk: dict
    vec_rank: int | None = None
    kw_rank: int | None = None
    vec_score: float | None = None
    extra: dict = field(default_factory=dict)


@runtime_checkable
class SearchIndex(Protocol):
    def vector_search(self, vector: list[float], limit: int) -> list[Candidate]: ...
    def keyword_search(self, query: str, limit: int) -> list[Candidate]: ...
