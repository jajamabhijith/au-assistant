"""Language and script detection (brief Task 3). Done in code: the model mislabelled Hinglish in testing."""

import re

HINGLISH_WORDS = re.compile(
    r"\b(hai|hain|ho|ka|ki|ke|ko|se|pe|par|mein|me|mera|meri|mere|mujhe|aap|aapka|kya|kaise|kitna|kitni|"
    r"kitne|kab|kahan|kyun|milega|milegi|milta|chahiye|karna|karni|karo|kar|liye|nahi|nhi|haan|bhi|aur|"
    r"saal|mahina|byaj|paisa|paise|khata|wala|wali|dena|lena|batao|bataiye|hoga|hogi)\b", re.I)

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


def conversation_language(message: str, previous_user_messages: list[str]) -> tuple[str, str]:
    """Short English-looking follow-ups ('and for seniors?') keep the language of the conversation."""
    lang = detect_language(message)
    if lang[0] == "english" and len(message.split()) < 5 and previous_user_messages:
        return detect_language(previous_user_messages[-1])
    return lang


def reply_instruction(language: str, script: str) -> str:
    return REPLY_IN.get((language, script), "the same language and script as the user")
