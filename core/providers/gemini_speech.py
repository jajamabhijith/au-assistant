"""
Speech to text with Gemini (Dec 20): the audio goes to a Gemini Flash model with an instruction to transcribe it
word for word. Uses the GEMINI_API_KEYS (the same pool idea as embeddings; keys without billing are skipped by the
pool after their first refusal). Audio is never stored; the text is not logged.

    STT_PROVIDER=gemini   STT_MODEL=gemini-3.5-flash-lite
"""

from core.providers.keypool import KeyPool
from core.providers.retry import call_with_keys

HOW = {"english": "The speaker uses English (Indian accent).",
       "hindi": "The speaker uses Hindi. Write the Hindi words in Devanagari script.",
       "hinglish": "The speaker mixes Hindi and English (Hinglish). Write it in Latin script, as Indians type it."}


# only proper names (spelling help), no everyday banking words: with "interest rate, senior citizen..." in the
# instruction, the model "heard" whole questions in pure silence (Dec 20 test)
NAMES = "AU, RTGS, NEFT, IMPS, UPI, KYC, NRE, NRO, FCNR, LIT, Altura, Vetta, Zenith, SwipeUp"


def instruction(language_hint: str | None) -> str:
    return ("You are a speech-to-text engine. Write down exactly the words spoken in the audio, nothing else. "
            + HOW.get(language_hint or "", "") +
            f" If one of these names is spoken, spell it like this: {NAMES}. "
            "Do not answer, translate, complete or guess anything. If you cannot hear clear human speech (silence, "
            "noise, music), reply exactly NO_SPEECH.")


class GeminiSpeech:
    def __init__(self, keys: list[str], model: str = "gemini-3.5-flash-lite", client_factory=None):
        self.model = model
        self.pool = KeyPool(f"gemini-stt:{model}", keys)
        self._clients: dict[str, object] = {}
        self._factory = client_factory or self._genai_client

    @staticmethod
    def _genai_client(key: str):
        from google import genai
        # v1beta: where the "-latest" model names and audio input live (the error on v1 was 'model not found')
        return genai.Client(api_key=key, http_options={"api_version": "v1beta"})

    def _client(self, key: str):
        if key not in self._clients:
            self._clients[key] = self._factory(key)
        return self._clients[key]

    def transcribe(self, audio: bytes, mime_type: str, language_hint: str | None = None) -> str:
        from google.genai import types
        mime = (mime_type or "audio/webm").split(";")[0].strip().lower()
        parts = [types.Part.from_bytes(data=audio, mime_type=mime), instruction(language_hint)]
        config = types.GenerateContentConfig(temperature=0.0, max_output_tokens=300)
        r = call_with_keys(self.pool, lambda key: self._client(key).models.generate_content(
            model=self.model, contents=parts, config=config), "speech", max_wait_s=3.0)
        text = (getattr(r, "text", "") or "").strip().strip('"').strip()
        return "" if "NO_SPEECH" in text.upper() else text