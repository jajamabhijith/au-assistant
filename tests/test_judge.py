import json

from eval.judge import load_runs, merge, pack, parse_verdicts
from eval.run import review_sheet


def run_folder(tmp_path, name, rows):
    d = tmp_path / name
    d.mkdir()
    (d / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return d


ROW = {"id": "B001", "category": "rates", "question": "18 month FD rate?", "answer": "7.00% p.a. [1]",
       "status": "answered", "route": "answer",
       "sources": [{"n": 1, "title": "FD rates", "url": "https://www.au.bank.in/fd", "date": "2026-09-01",
                    "date_kind": "effective"}]}


def test_load_runs_later_wins_and_skips_errors(tmp_path):
    a = run_folder(tmp_path, "a", [ROW, {**ROW, "id": "B002", "status": "error", "answer": ""}])
    b = run_folder(tmp_path, "b", [{**ROW, "answer": "7.00% newer [1]"}])
    rows = load_runs([str(a), str(b)])
    assert [r["id"] for r in rows] == ["B001"] and rows[0]["answer"].startswith("7.00% newer")


def test_pack_has_sources_text_and_gold(tmp_path):
    a = run_folder(tmp_path, "a", [ROW, {**ROW, "id": "B003"}])
    paths = pack([str(a)], batch=1, fetch=lambda q, url: [f"[Rates]\n| 15 m 1 d - 18 m | 7.00% |  ({url})"],
                 out=tmp_path / "judge")
    text = paths[0].read_text(encoding="utf-8")
    assert len(paths) == 2 and "## B001" in text and "7.00%" in text
    assert "https://www.au.bank.in/fd" in text and "EXPECTED BEHAVIOUR" in text


def test_item_shows_gold_from_live_site():
    from eval.judge import item_md
    md = item_md(ROW, {"category": "rates", "language": "english", "gold": "7.25% general",
                       "must_contain": ["7.25; 7.75"], "expected_behaviour": "x"}, {})
    assert "GOLD (person, from TODAY's live site): 7.25% general 7.25; 7.75" in md


def test_parse_verdicts_from_chat_text():
    text = ('Here you go:\n```csv\nid,verdict,stale,unsupported,notes\n'
            'B001,correct,y,,"matches source; live is 7.25%"\nB002,Wrong,,"invented fee",bad\nB003,maybe,,,x\n```\nThanks')
    v = parse_verdicts(text)
    assert v["B001"]["stale"] == "y" and v["B002"]["verdict"] == "wrong" and "B003" not in v


def test_merge_keeps_person_column_and_measures_agreement(tmp_path):
    from openpyxl import load_workbook

    from eval.run import score_review
    rows = [{"id": i, "category": "rates", "question": "q", "answer": "a", "status": "answered", "missing": [],
             "leaked": [], "cited": [], "ok_source": True, "ok_language": None} for i in ("B001", "B002", "B003")]
    review = review_sheet(rows, {}, tmp_path / "review.xlsx")
    wb = load_workbook(review)
    head = [c.value for c in wb.active[1]]
    wb.active.cell(2, head.index("verdict") + 1, "correct")                     # person judged B001
    wb.active.cell(3, head.index("verdict") + 1, "partly")                      # person judged B002
    wb.active.cell(4, head.index("verdict") + 1, "partly")                      # left by the OLD merge ...
    wb.active.cell(4, head.index("notes") + 1, "[judge] meh")                   # ... marked [judge]
    wb.save(review)
    v = tmp_path / "verdicts_01.csv"
    v.write_text("id,verdict,stale,unsupported,notes\nB001,correct,y,,ok\nB002,wrong,,x,bad\nB003,partly,,,meh\n",
                 encoding="utf-8")
    text = merge([str(v)], [str(review)])
    assert "Agreement with person verdicts: 1/2 = 50%" in text and "NOT yet trusted" in text and "cleaned 1" in text
    ws = load_workbook(review).active
    head = [c.value for c in ws[1]]
    assert ws.cell(4, head.index("verdict") + 1).value is None                 # old judge fill removed
    assert ws.cell(2, head.index("judge") + 1).value == "correct (stale)"
    assert "Agreement with person verdicts: 1/2" in merge([str(v)], [str(review)])   # re-merge: still honest
    score = score_review(review)
    assert "by a person: 2, by the LLM judge: 1" in score and "| all | 3 |" in score


def test_sample_spreads_over_judge_verdicts(tmp_path):
    from eval.judge import sample
    rows = [{"id": f"B{i:03d}", "category": c, "question": "q", "answer": "a", "status": "answered", "missing": [],
             "leaked": [], "cited": [], "ok_source": True, "ok_language": None}
            for i, c in enumerate(["rates"] * 6 + ["cards"] * 6)]
    review = review_sheet(rows, {}, tmp_path / "review.xlsx")
    v = tmp_path / "verdicts_01.csv"
    v.write_text("id,verdict,stale,unsupported,notes\n" + "".join(
        f"B{i:03d},{['correct', 'partly', 'wrong'][i % 3]},,,x\n" for i in range(12)), encoding="utf-8")
    merge([str(v)], [str(review)])
    ids, where = sample([str(review)], 6)
    assert len(ids) == 6 and sample([str(review)], 6)[0] == ids and set(where[i] for i in ids) == {str(review)}


def test_calib_packs_only_person_graded_answers_and_agree(tmp_path):
    from openpyxl import load_workbook

    from eval.judge import agree, calib
    rows = [{**ROW, "id": i, "missing": [], "leaked": [], "cited": [], "ok_source": True, "ok_language": None}
            for i in ("B001", "B002", "B003")]
    run = run_folder(tmp_path, "run1", rows)
    review = review_sheet(rows, {}, run / "review.xlsx")
    wb = load_workbook(review)
    head = [c.value for c in wb.active[1]]
    wb.active.cell(2, head.index("verdict") + 1, "correct")
    wb.active.cell(3, head.index("verdict") + 1, "wrong")
    wb.save(review)
    out = tmp_path / "calib"
    out.mkdir()
    (out / "batch_09.md").write_text("old")                                   # leftover is removed
    paths = calib([str(review)], fetch=lambda q, u: ["text"], out=out)
    text = paths[0].read_text(encoding="utf-8")
    assert len(paths) == 1 and "## B001" in text and "## B002" in text and "## B003" not in text
    assert not (out / "batch_09.md").exists() and "correct" not in text.split("ANSWER")[0].lower().replace("correct /", "")
    v = out / "calib_01.csv"
    v.write_text("id,verdict,stale,unsupported,notes\nB001,partly,,,minor\nB002,wrong,,,bad\n", encoding="utf-8")
    rep = agree([str(v)], [str(review)])
    assert "1/2 = 50%" in rep and "Wrong vs not wrong: **2/2 = 100%**" in rep and "judge stricter in 1" in rep
    assert (out / "agree.md").exists()