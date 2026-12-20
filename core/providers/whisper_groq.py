"""Speech to text through Groq's Whisper (OpenAI-compatible audio API). Amazon Transcribe replaces it in the finals
(core/providers/__init__.py: make_speech).

- the same Groq keys as the LLM, with their own pool (Whisper has its own limits per key)
- language: English -> 'en', Hindi -> 'hi'; Hinglish is left to Whisper's detection
- a short prompt with AU product words and banking short forms, so 'RTGS', 'Altura' or 'byaj' are spelled right
- audio is never stored: it goes to the provider and the text comes back
"""

from core.providers.keypool import KeyPool
from core.providers.retry import call_with_keys

LANGUAGE = {"english": "en", "hindi": "hi"}
PROMPT = ("AU Small Finance Bank. FD, RD, NEFT, RTGS, IMPS, UPI, KYC, PAN, Aadhaar, NRE, NRO, FCNR, debit card, "
          "credit card, LIT, Altura, Vetta, Zenith, SwipeUp, AU 0101, video banking, savings account, interest rate, "
          "byaj, kitna, khata, senior citizen.")
EXT = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/m4a": "m4a", "audio/mpeg": "mp3",
       "audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav"}


class GroqWhisper:
    def __init__(self, keys: list[str], base_url: str, model: str = "whisper-large-v3-turbo", timeout_s: float = 30.0,
                 client_factory=None):
        self.model, self.base_url, self.timeout_s = model, base_url, timeout_s
        self.pool = KeyPool(f"groq:{model}", keys)
        self._clients: dict[str, object] = {}
        self._factory = client_factory or self._openai_client

    def _openai_client(self, key: str):
        from openai import OpenAI
        return OpenAI(api_key=key, base_url=self.base_url, timeout=self.timeout_s, max_retries=0)

    def _client(self, key: str):
        if key not in self._clients:
            self._clients[key] = self._factory(key)
        return self._clients[key]

    def transcribe(self, audio: bytes, mime_type: str, language_hint: str | None = None) -> str:
        mime = (mime_type or "audio/webm").split(";")[0].strip().lower()
        extra = {"language": LANGUAGE[language_hint]} if language_hint in LANGUAGE else {}
        r = call_with_keys(self.pool, lambda key: self._client(key).audio.transcriptions.create(
            file=(f"question.{EXT.get(mime, 'webm')}", audio, mime), model=self.model, prompt=PROMPT,
            response_format="json", temperature=0, **extra), "speech", max_wait_s=2.0)   # then the next provider
        return (getattr(r, "text", "") or "").strip()