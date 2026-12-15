import pytest

from core.common.language import conversation_language, detect_language, reply_instruction


@pytest.mark.parametrize("text,expected", [
    ("What is the FD rate for 1 year?", ("english", "latin")),
    ("fd pe senior citizen ko kitna byaj milega 1 saal ke liye?", ("hinglish", "latin")),
    ("NEFT ka daily limit kitna hai app se?", ("hinglish", "latin")),
    ("मेरा डेबिट कार्ड खो गया है, अब मुझे क्या करना चाहिए?", ("hindi", "devanagari")),
    ("FD ब्याज दर क्या है?", ("hindi", "devanagari")),
])
def test_detect(text, expected):
    assert detect_language(text) == expected


def test_short_follow_up_keeps_language():
    assert conversation_language("and senior citizen?", ["fd pe kitna byaj milega 1 saal ke liye"]) == ("hinglish", "latin")
    assert conversation_language("What about the Vetta card annual fee?", ["kitna byaj milega"]) == ("english", "latin")


def test_reply_instruction():
    assert "Devanagari" in reply_instruction("hindi", "devanagari")
    assert reply_instruction("tamil", "other").startswith("the same language")


def test_explicit_language_request_wins_and_sticks():
    from core.common.language import conversation_language
    assert conversation_language("yeh Hindi mein batao", ["FD rates?"]) == ("hindi", "devanagari")
    assert conversation_language("aur 3 saal ke liye?", ["FD rates?", "yeh Hindi mein batao"]) == ("hindi", "devanagari")
    assert conversation_language("ok, now in English please", ["Hindi mein batao"]) == ("english", "latin")
    assert conversation_language("What about RD?", ["Hindi mein batao", "now in English please"]) == ("english", "latin")
    assert conversation_language("हिंदी में बताइए", []) == ("hindi", "devanagari")
    assert conversation_language("Is Hindi support available in the app?", []) == ("english", "latin")