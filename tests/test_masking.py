import pytest

from core.common.masking import OUTPUT_SKIP, luhn_ok, mask_pii, scrub_numbers

MASKED = [
    ("My account number is 2201234567890123, why was 500 rupees debited?", "[ACCOUNT NUMBER]", "account number"),
    ("My OTP is 482913, please complete the transfer", "OTP is [OTP/PIN]", "OTP/PIN"),
    ("card 4111 1111 1111 1111 expired, what now?", "[CARD NUMBER]", "card number"),
    ("Aadhaar 2345 6789 0123 aur PAN ABCDE1234F se KYC ho jayega?", "[AADHAAR]", "Aadhaar"),
    ("Aadhaar 2345 6789 0123 aur PAN ABCDE1234F se KYC ho jayega?", "[PAN]", "PAN"),
    ("call me on 9876543210 or +91 98765 43210", "[PHONE NUMBER] or [PHONE NUMBER]", "phone number"),
    ("send money to ramesh@okaxis", "[UPI ID]", "UPI ID"),
    ("my email is ramesh.k@gmail.com", "[EMAIL]", "email"),
    ("mera mpin 4321 hai, block karo", "mpin [OTP/PIN]", "OTP/PIN"),
]
UNTOUCHED = [
    "FD of 500000 for 12 months, rate kya hai?",
    "Is ₹1,50,000 under 80C allowed?",
    "Call 1800 1200 1200 for help",
    "What is the IFSC code AUBL0002011?",
    "dedh lakh ki FD 2 saal ke liye",
    "Senior citizen rate for 60 months",
    "How to reset MPIN in the AU 0101 app?",
    "OTP 3 baar galat dala, 30 minute baad try karu?",
]


@pytest.mark.parametrize("text,expected,label", MASKED)
def test_masked(text, expected, label):
    masked, found = mask_pii(text)
    assert expected in masked and label in found


@pytest.mark.parametrize("text", UNTOUCHED)
def test_not_masked(text):
    assert mask_pii(text) == (text, [])


def test_no_digits_survive():
    masked, _ = mask_pii("Transfer 5000 from account 2201123456789, OTP is 482913")
    assert "2201123456789" not in masked and "482913" not in masked and "5000" in masked


def test_output_keeps_bank_contacts():
    answer = "Email customercare@aubank.in or call 1800 1200 1200. OTP 123456 never share."
    masked, found = mask_pii(answer, skip=OUTPUT_SKIP)
    assert "customercare@aubank.in" in masked and "1800 1200 1200" in masked and "123456" not in masked


def test_luhn():
    assert luhn_ok("4111111111111111") and not luhn_ok("4111111111111112")


def test_scrub_numbers():
    assert scrub_numbers("transfer from 2201123456789 now") == "transfer from [number] now"
