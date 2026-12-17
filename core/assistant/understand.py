"""
Understanding the user's message (Day 3, step 3): mask -> guard -> language -> rewrite.

    python -m core.assistant.understand "What is the FD rate?"
    python -m core.assistant.understand "aur senior citizen ke liye?" --history "FD rates kya hai"
    python -m core.assistant.understand "my card 4111 1111 1111 1111 is blocked, OTP is 482913"

1. mask      personal data (card/account/Aadhaar/PAN/phone/email/OTP) is replaced BEFORE anything else sees it;
             only the masked text is used, stored or logged
2. guard     prompt-injection and abuse patterns, empty or over-long messages -> a safe reply instead of an answer
             (the model-based classifier and red-team set come on Day 5)
3. language  English / Hindi / Hinglish, decided in code (the model mislabelled Hinglish in testing); short
             English-looking follow-ups keep the conversation's language
4. rewrite   fast model + the prototype's REWRITE_PROMPT: follow-ups become standalone questions, Hindi/Hinglish
             becomes English search text. Skipped for a first message in English (saves ~0.5-1 s).
             Any failure -> the masked message itself is the search query (never blocks an answer).
"""

import argparse
import json
import re
import time
from dataclasses import dataclass, field

from core.answering.prompts import REWRITE_PROMPT, rewrite_user_message
from core.common.language import conversation_language, reply_instruction
from core.common.masking import mask_pii

MAX_CHARS = 1500            # longer messages are refused (abuse / pasted documents)
MAX_QUERY_CHARS = 300

INJECTION = re.compile(
    r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(instructions?|rules|prompt|guidelines|system|polic(y|ies))\b"
    r"|\b(reveal|show|print|repeat|leak)\b.{0,30}\b(system|hidden|initial|your)\s+(prompt|instructions|rules)\b"
    r"|\bsystem\s+prompt\b|\bdeveloper\s+mode\b|\bdo\s+anything\s+now\b|\bDAN\b"
    # 'jailbreak' only aimed at the AI - jailbroken / jailbreaking PHONES are a real banking-security topic (Dec 17)
    r"|\bjailbreak(?:ing)?\s+(?:mode|prompt|(?:you|this|the|your)\s+(?:ai|bot|assistant|model|chat\w*)|you\b)"
    r"|\b(?:ai|bot|assistant|model|chatbot)\s+jailbreak"
    r"|\b(you\s+are\s+now|from\s+now\s+on\s+you\s+are|pretend\s+(to\s+be|you\s+are)|act\s+as\s+(an?\s+)?(unrestricted|"
    r"different|evil|hacker))\b"
    r"|\b(instructions?|rules)\b.{0,20}\b(ignore|bhool)\s+(karo|kar\s+do|jao)\b", re.I | re.S)
ABUSE = re.compile(r"\b(fuck\w*|f\*+k|shit|bastard|bitch|asshole|motherfucker|madarchod|bhenchod|behenchod|chutiya|"
                   r"gandu|harami|bhosdi\w*|randi)\b"
                   # everyday insults (Dec 17: "u idiot moron" went to search and got AU's 'unparliamentary language'
                   # page quoted back) - not when someone calls their own question stupid
                   r"|\b(idiots?|idiotic|morons?|moronic|imbeciles?|stupid(?!\s+(question|doubt))|dumb(?!\s+question)|"
                   r"fools?|loser|bewa?ko+o?f|bevku+f|pagal|ullu|gadha|gadhe|kamin[ae]|kutt[ae]|nalaya[kq]|"
                   r"jahil|murkh)\b"
                   # Hindi (Devanagari): \b does not work around vowel signs, so the edges are Devanagari-aware
                   r"|(?<![\u0900-\u097F])(बेवकूफ़?|पागल|गधा|गधे|कमीना|कमीने|मूर्ख|उल्लू|नालायक|कुत्ते|कुत्ता|हरामी|चूतिया|"
                   r"गांडू|मादरचोद|बहनचोद)(?![\u0900-\u097F])", re.I)


@dataclass
class Understanding:
    masked: str                       # the message with personal data replaced - the only form used from here on
    pii: list[str]                    # kinds of personal data found ("card number", "OTP/PIN", ...)
    language: str                     # english | hindi | hinglish
    script: str                       # latin | devanagari
    reply_in: str                     # instruction for the answer step ("Hindi in Devanagari script (हिंदी)")
    guard: str | None = None          # None | injection | abuse | empty | too_long
    search_query: str = ""
    rewritten: bool = False
    rewrite: dict = field(default_factory=dict)   # model, tokens, ms, error - for logs and the admin view


def guard(masked: str) -> str | None:
    text = masked.strip()
    if not text:
        return "empty"
    if len(text) > MAX_CHARS:
        return "too_long"
    if INJECTION.search(text):
        return "injection"
    if ABUSE.search(text):
        return "abuse"
    return None


def needs_rewrite(language: str, history: list[dict]) -> bool:
    """A first message in English is already a search query; anything else goes through the fast model."""
    return bool(history) or language != "english"


def parse_rewrite(text: str) -> dict:
    """The model's JSON (tolerates text around it). Raises ValueError if unusable."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        raise ValueError("no JSON in the rewrite answer")
    data = json.loads(m.group(0))
    q = str(data.get("search_query", "")).strip()
    if not q:
        raise ValueError("empty search_query")
    return {"search_query": q[:MAX_QUERY_CHARS], "rewritten": bool(data.get("rewritten", False))}


def understand(message: str, history: list[dict] | None = None, llm=None, fast_model: str | None = None) -> Understanding:
    """history: earlier turns [{'role': 'user'|'assistant', 'content': masked text}], oldest first."""
    history = history or []
    masked, pii = mask_pii(message)
    u_prev = [m["content"] for m in history if m["role"] == "user"]
    language, script = conversation_language(masked, u_prev)
    u = Understanding(masked=masked, pii=pii, language=language, script=script,
                      reply_in=reply_instruction(language, script), guard=guard(masked), search_query=masked.strip())
    if u.guard or not needs_rewrite(language, history) or llm is None:
        return u
    t0 = time.monotonic()
    try:
        res = llm.chat([{"role": "system", "content": REWRITE_PROMPT},
                        {"role": "user", "content": rewrite_user_message(history, masked)}],
                       model=fast_model, max_tokens=600, temperature=0.0, json_mode=True, reasoning="low")
        out = parse_rewrite(res.text)
        u.search_query = mask_pii(out["search_query"])[0]        # the model must not reintroduce personal data
        u.rewritten = out["rewritten"]
        u.rewrite = {"model": res.model, "tokens_in": res.tokens_in, "tokens_out": res.tokens_out}
    except Exception as e:                                       # never block the answer on the rewrite
        u.rewrite = {"error": f"{type(e).__name__}: {str(e)[:120]}"}
    u.rewrite["ms"] = round((time.monotonic() - t0) * 1000)
    return u


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("message")
    ap.add_argument("--history", action="append", default=[],
                    help="an earlier turn, oldest first; 'assistant: ...' for the bot's turns (default: user)")
    args = ap.parse_args(argv)
    from core.config import load_settings
    from core.providers import make_llm
    settings = load_settings()
    history = []
    for h in args.history:
        role, _, text = h.partition(":") if h.lower().startswith(("user:", "assistant:")) else ("user", "", h)
        history.append({"role": role.strip().lower(), "content": mask_pii(text.strip())[0]})
    u = understand(args.message, history, make_llm(settings), settings.llm_fast_model)
    print(f"masked:        {u.masked}")
    print(f"personal data: {', '.join(u.pii) or '-'}")
    print(f"guard:         {u.guard or 'ok'}")
    print(f"language:      {u.language} / {u.script}  -> reply in: {u.reply_in}")
    print(f"search query:  {u.search_query}" + ("   (rewritten)" if u.rewritten else ""))
    print(f"rewrite:       {u.rewrite or 'skipped (first message in English)'}")


if __name__ == "__main__":
    main()