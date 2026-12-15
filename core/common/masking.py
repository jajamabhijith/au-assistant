"""
Personal-data masking (brief Task 4, R4.2).

Runs in code on every user message BEFORE query rewriting, search, the model, history or logs, so the
model never sees real numbers and cannot repeat or leak them. Answers are masked again on the way out.
"""

import re

OUTPUT_SKIP = ("email", "phone number", "UPI ID")   # answers may contain the bank's own contacts


def luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for d in reversed(digits):
        n = int(d)
        if alt:
            n = n * 2 - 9 if n > 4 else n * 2
        total, alt = total + n, not alt
    return total % 10 == 0


PII_RULES = [   # (label, pattern) - order matters: specific ones first
    ("OTP/PIN", re.compile(r"\b(?:otp|one[\s-]?time[\s-]?password|m?pin|cvv|cvc|password|passcode)\b"
                           r"\s*(?:is|was|=|:|-|no\.?|number|code|hai|tha)?\s*(?:is\s*)?[:\-]?\s*"
                           r"(?!0101\b)(\d{3,8})\b", re.I)),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.I)),
    ("UPI ID", re.compile(r"\b[\w.\-]{2,}@(?:ok[a-z]+|ybl|ibl|axl|paytm|upi|apl|ptyes|ptaxis|pthdfc|ptsbi|"
                          r"jupiteraxis|fbl|axisbank|icici|sbi|hdfcbank|aubank|kotak|yesbank|idfcbank)\b", re.I)),
    ("email", re.compile(r"\b[\w.+\-]+@[\w\-]+\.[\w.\-]+\b")),
    ("card number", re.compile(r"(?<!\d)(?:\d[ \-]?){12,18}\d(?!\d)")),
    ("Aadhaar", re.compile(r"(?<!\d)[2-9]\d{3}[ \-]?\d{4}[ \-]?\d{4}(?!\d)")),
    ("phone number", re.compile(r"(?<![\d\-])(?:\+91[ \-]?|0)?[6-9]\d{4}[ \-]?\d{5}(?!\d)")),
    ("account number", re.compile(r"(?<!\d)\d{9,18}(?!\d)")),
]


def mask_pii(text: str, skip: tuple[str, ...] = ()) -> tuple[str, list[str]]:
    """Returns (masked text, sorted labels found). Card numbers must pass the Luhn check."""
    found: list[str] = []

    def sub(label, pat, t):
        def rep(m):
            raw = m.group(0)
            digits = re.sub(r"\D", "", raw)
            if label == "card number" and not (13 <= len(digits) <= 19 and luhn_ok(digits)):
                return raw                      # not a card - may still be an account/Aadhaar number
            found.append(label)
            if label == "OTP/PIN":              # keep the word "OTP", hide only the digits
                return raw[:m.start(1) - m.start(0)] + "[OTP/PIN]"
            return f"[{label.upper()}]"
        return pat.sub(rep, t)

    for label, pat in PII_RULES:
        if label not in skip:
            text = sub(label, pat, text)
    return text, sorted(set(found))


def scrub_numbers(text: str) -> str:
    """Last safety net for search queries and logs: any 9-18 digit run becomes [number]."""
    return re.sub(r"\b\d{9,18}\b", "[number]", text)
