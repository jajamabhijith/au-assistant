from core.answering.prompts import SYSTEM_PROMPT, format_sources


def test_table_labelled_and_date_filled():
    c = {"header": "Page: FD\nSection: A > 2. Senior Citizen FD Rates\nType: rates | Checked: 2026-12-07",
         "heading": "A > 2. Senior Citizen FD Rates", "kind": "table", "content_type": "rates",
         "url": "https://www.au.bank.in/x", "text": "w.e.f. 07-Dec-26\n| Tenures | Rate |"}
    out = format_sources([c])
    assert out.startswith("[S1] Page: FD")
    assert "Type: rates | Effective: 2026-12-07 | Checked: 2026-12-07" in out
    assert "THIS TABLE IS: A > 2. Senior Citizen FD Rates" in out


def test_system_prompt_has_all_rules():
    for rule in ("SOURCES ONLY", "CITE", "DATES", "ASK WHEN IT DEPENDS", "LANGUAGE", "NO ADVICE",
                 "SERVICE REQUESTS", "PERSONAL DATA", "NOTHING INVENTED", "STAY ON TOPIC", "STYLE"):
        assert rule in SYSTEM_PROMPT
