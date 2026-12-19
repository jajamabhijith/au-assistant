"""Language and script detection (brief Task 3). Done in code: the model mislabelled Hinglish in testing."""

import re

HINGLISH_WORDS = re.compile(
    r"\b(hai|hain|ho|ka|ki|ke|ko|se|pe|par|mein|me|mera|meri|mere|mujhe|aap|aapka|kya|kaise|kitna|kitni|"
    r"kitne|kab|kahan|kyun|milega|milegi|milta|chahiye|karna|karni|karo|kar|liye|nahi|nhi|haan|bhi|aur|"
    r"saal|mahina|byaj|paisa|paise|khata|wala|wali|dena|lena|batao|bataiye|hoga|hogi|"
    # Dec 19 (benchmark: 'UPI PIN bhool gaya, naya kaise banau?' was read as English) - common verbs and pronouns;
    # words that are also English ('main', 'band', 'mil', 'kal') are left out on purpose
    r"gaya|gayi|gaye|naya|nayi|naye|banau|banaun|banaye|banana|kaha|kahaan|karu|karun|karein|kare|karte|karta|"
    r"dikhao|dikhaye|jao|jaye|jana|jaana|pichle|pichla|saare|saari|sab|apna|apni|apne|hota|hoti|hote|raha|rahi|"
    r"rahe|tha|thi|bhool|bhul|chalega|chalegi|lagega|lagegi|lagta|lagti|rakhna|rakhoon|chalu|kholna|kholu|kholne|"
    r"hua|hui|abhi|aaj|kuch|koi|sakta|sakte|sakti|wapas|chahta|chahti|dobara|theek|kyunki|lekin|matlab|accha|acha|"
    r"yeh|ye|woh|wo|iska|iski|uska|uski|unka|humein|hum|tum|tera|kaun|kaunsa|kaunsi|kis|kisi|jab|tab|agar)\b", re.I)

REPLY_IN = {("english", "latin"): "English",
            ("hindi", "devanagari"): "Hindi in Devanagari script (हिंदी)",
            ("hinglish", "latin"): "Hinglish (Hindi written in English letters)"}


def detect_language(text: str) -> tuple[str, str]:
    """(language, script): hindi/devanagari if >30% Devanagari letters; hinglish if >=2 common Hindi words."""
    letters = re.findall(r"[A-Za-zऀ-ॿ]", text)
    dev = sum(1 for ch in letters if "ऀ" <= ch <= "ॿ") / max(len(letters), 1)
    if dev > 0.3:
        return "hindi", "devanagari"
    if len(HINGLISH_WORDS.findall(text)) >= 2:
        return "hinglish", "latin"
    return "english", "latin"


ASKED_FOR = [   # an explicit request for a reply language beats detection, and sticks for the next turns
    (re.compile(r"\b(in|me|mein|mai|main)\s+hindi\b|\bhindi\s+(me|mein|mai|main|men)\b|हिंदी\s*में|हिन्दी\s*में", re.I),
     ("hindi", "devanagari")),
    (re.compile(r"\b(in|me|mein|mai|main)\s+english\b|\benglish\s+(me|mein|mai|main|men)\b|अंग्रेज़?ी\s*में", re.I),
     ("english", "latin")),
    (re.compile(r"\b(in|me|mein)\s+hinglish\b|\bhinglish\s+(me|mein)\b", re.I), ("hinglish", "latin")),
]


def asked_language(text: str) -> tuple[str, str] | None:
    for pattern, lang in ASKED_FOR:
        if pattern.search(text):
            return lang
    return None


def conversation_language(message: str, previous_user_messages: list[str]) -> tuple[str, str]:
    """1. an explicit request in this message ('Hindi mein batao') 2. a message in Devanagari is Hindi
    3. an earlier explicit request still holds (most recent wins) 4. short English-looking follow-ups ('and for
    seniors?') keep the language of the conversation 5. otherwise what the message is written in."""
    asked = asked_language(message)
    if asked:
        return asked
    lang = detect_language(message)
    if lang[0] == "hindi":
        return lang
    for earlier in reversed(previous_user_messages):
        asked = asked_language(earlier)
        if asked:
            return asked
    if lang[0] == "english" and len(message.split()) < 5 and previous_user_messages:
        return detect_language(previous_user_messages[-1])
    return lang


def reply_instruction(language: str, script: str) -> str:
    return REPLY_IN.get((language, script), "the same language and script as the user")