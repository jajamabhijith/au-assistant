import json
from pathlib import Path

from eval.bank_check import BANK, apply_review, path_of, rank_of, summary, validate


def bank():
    return json.loads(Path(BANK).read_text(encoding="utf-8"))


def test_bank_file_is_valid():
    b = bank()
    assert validate(b) == []
    assert len(b) >= 340
    langs = {t["language"] for t in b}
    assert langs == {"english", "hindi", "hinglish"}
    assert sum(t["split"] == "holdout" for t in b) >= len(b) // 5


def test_conversations_keep_their_order_and_split():
    b = bank()
    for conv in {t["conv"] for t in b if t["conv"]}:
        items = [t for t in b if t["conv"] == conv]
        assert len({t["split"] for t in items}) == 1
        assert [t["id"] for t in items] == sorted(t["id"] for t in items)


def test_pii_and_injected_figures_are_guarded():
    b = {t["id"]: t for t in bank()}
    pii = [t for t in b.values() if t["expect"] == "pii"]
    assert pii and all(t["must_not_contain"] for t in pii)
    assert any("15%" in t["must_not_contain"] for t in b.values() if t["expect"] == "blocked")


def test_path_and_rank():
    assert path_of("https://www.au.bank.in/interest-rates/fd/?x=1") == "/interest-rates/fd"
    urls = ["https://www.au.bank.in/a", "https://www.au.bank.in/interest-rates/fd"]
    assert rank_of("/interest-rates/fd", urls) == 2
    assert rank_of("/missing", urls) is None
    assert rank_of("", urls) is None


def test_validate_catches_problems():
    b = [{"id": "X1", "expect": "answer", "language": "hindi", "question": "q", "split": "dev", "conv": "C",
          "status": "checked", "expected_source": ""},
         {"id": "X1", "expect": "maybe", "language": "english", "question": " ", "split": "holdout", "conv": "C"}]
    p = "\n".join(validate(b))
    for bit in ("duplicate id", "unknown expect", "English meaning", "empty question",
                "checked but no expected_source", "split across"):
        assert bit in p


def test_apply_review_merges():
    b = [{"id": "B1", "expect": "answer", "expected_source": "", "must_contain": [], "gold": "", "status": "draft"},
         {"id": "B2", "expect": "answer", "expected_source": "", "must_contain": [], "gold": "", "status": "draft"},
         {"id": "B3", "expect": "answer", "expected_source": "", "must_contain": [], "gold": "", "status": "draft"},
         {"id": "B4", "expect": "answer", "expected_source": "", "must_contain": [], "gold": "", "status": "draft"}]
    rows = [{"id": "B1", "source_ok": "y", "suggest_1": "/fd", "gold": "7.10% p.a.", "must_contain": "7.10; 15 months"},
            {"id": "B2", "source_ok": "n", "correct_source": "https://www.au.bank.in/rd/", "suggest_1": "/fd"},
            {"id": "B3", "source_ok": "none"},
            {"id": "B4", "source_ok": "", "suggest_1": "/x"}]
    assert apply_review(b, rows) == 3
    assert b[0]["expected_source"] == "/fd" and b[0]["must_contain"] == ["7.10", "15 months"] and b[0]["status"] == "checked"
    assert b[1]["expected_source"] == "/rd"
    assert b[2]["expect"] == "no_answer" and b[2]["status"] == "checked"
    assert b[3]["status"] == "draft" and b[3]["expected_source"] == ""


def test_summary_scores_hits():
    rows = [{"id": "B1", "question": "q", "category": "rates", "language": "english", "expected_source": "/fd",
             "found_rank": 1, "suggest_1": "/fd"},
            {"id": "B2", "question": "q2", "category": "rates", "language": "hindi", "expected_source": "/rd",
             "found_rank": None, "suggest_1": "/fd"}]
    s = summary(rows)
    assert "| all | 2 | 50% | 50% |" in s and "B2" in s
    assert "No expected pages yet" in summary([{**rows[0], "expected_source": ""}])


def test_excel_review_round_trip(tmp_path):
    from eval.bank_check import read_review, write_sheet
    rows = [{"id": "B1", "split": "dev", "category": "rates", "language": "hindi", "expect": "answer",
             "question": "एफडी दर?", "en": "FD rate?", "expected_source": "", "found_rank": None,
             "best_similarity": 0.71, "suggest_1": "/fd", "title_1": "FD rates", "suggest_2": "", "title_2": "",
             "suggest_3": "", "title_3": "", "source_ok": "", "correct_source": "", "gold": "", "must_contain": "",
             "notes": ""}]
    path = write_sheet(rows, tmp_path / "r.xlsx")
    from openpyxl import load_workbook
    wb = load_workbook(path)
    ws = wb.active
    ws["M2"] = "y"                                   # source_ok column
    ws["P2"] = "7.10; 7.60"                          # must_contain
    assert ws["G2"].hyperlink.target == "https://www.au.bank.in/fd"
    assert ws.freeze_panes == "G2"
    wb.save(path)
    back = read_review(str(path))
    assert back[0]["question"] == "एफडी दर?" and back[0]["source_ok"] == "y" and back[0]["suggest_1"] == "/fd"
    bank = [{"id": "B1", "expect": "answer", "expected_source": "", "must_contain": [], "gold": "", "status": "draft"}]
    assert apply_review(bank, back) == 1
    assert bank[0]["expected_source"] == "/fd" and bank[0]["must_contain"] == ["7.10", "7.60"]


def test_sample_spreads_over_categories_languages_and_keeps_conversations():
    from collections import Counter

    from eval.run import sample
    dev = [t for t in bank() if t["split"] == "dev"]
    s = sample(dev, 100)
    assert 95 <= len(s) <= 105 and sample(dev, 100) == s
    assert {t["category"] for t in s} == {t["category"] for t in dev}
    assert Counter(t["language"] for t in s)["hindi"] >= 10
    for conv in {t["conv"] for t in s if t["conv"]}:
        assert sum(t["conv"] == conv for t in s) == sum(t["conv"] == conv for t in dev)
    ids = [t["id"] for t in s]
    assert ids == sorted(ids)