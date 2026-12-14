from ingest.activate import SMOKE, any_word_query, found


def test_found_checks_url_and_title():
    results = [("https://www.au.bank.in/personal-banking/credit-cards/zenith-plus-credit-card", "AU Zenith+ Credit Card")]
    assert found(results, ["zenith"]) and not found(results, ["locker"])


def test_smoke_questions_have_expected_words():
    assert len(SMOKE) >= 8 and all(q and words for q, words in SMOKE)


def test_any_word_query():
    assert any_word_query("Where can I download the account closure form?") == "download | account | closure | form"