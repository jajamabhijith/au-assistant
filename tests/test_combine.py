import json

from eval.combine import combine


def write_run(root, name, rows):
    d = root / name
    d.mkdir(parents=True)
    (d / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_latest_answer_wins_and_verdicts_match_the_answer(tmp_path):
    from openpyxl import load_workbook
    root = tmp_path / "results"
    base = {"question": "q", "status": "answered", "route": "answer", "sources": [{"url": "https://au.bank.in/x"}]}
    write_run(root, "20261219-1657", [{**base, "id": "B001", "answer": "old"}, {**base, "id": "B002", "answer": "b2"}])
    write_run(root, "20261219-1901", [{**base, "id": "B002", "answer": "", "status": "error"},
                                      {**base, "id": "B003", "answer": "", "status": "error"}])
    write_run(root, "20261219-2308", [{**base, "id": "B001", "answer": "new"}])
    (root / "judge").mkdir()
    (root / "judge" / "verdicts_01.csv").write_text("id,verdict,stale,unsupported,notes\nB001,wrong,,,old bad\n"
                                                    "B002,correct,y,,fine\n", encoding="utf-8")
    (root / "judge" / "rerun_01.csv").write_text("id,verdict,stale,unsupported,notes\nB001,correct,,,fixed\n",
                                                 encoding="utf-8")
    out = tmp_path / "all.xlsx"
    text = combine(root, out)
    assert "3 questions from 3 runs" in text and "answered 2, errors 1" in text
    ws = load_workbook(out).active
    head = [c.value for c in ws[1]]
    rows = {r[0]: dict(zip(head, r, strict=False)) for r in ws.iter_rows(min_row=2, values_only=True)}
    assert rows["B001"]["answer"] == "new" and rows["B001"]["judge_verdict"] == "correct"     # rerun verdict
    assert rows["B002"]["answer"] == "b2" and rows["B002"]["judge_verdict"] == "correct (stale)"  # error didn't win
    assert rows["B003"]["status"] == "error"


def test_sheet_keeps_typed_verdicts_and_judge_writes_back(tmp_path, monkeypatch):
    from openpyxl import load_workbook

    import eval.combine as c
    root = tmp_path / "results"
    base = {"question": "q", "status": "answered", "route": "answer", "sources": []}
    write_run(root, "20261219-1657", [{**base, "id": "B001", "answer": "a1"}, {**base, "id": "B002", "answer": "a2"}])
    sheet = tmp_path / "all.xlsx"
    c.combine(root, sheet)
    wb = load_workbook(sheet)
    ws = wb.active
    head = [x.value for x in ws[1]]
    ws.cell(2, head.index("your_verdict") + 1, "correct")                  # you graded B001 in the sheet
    wb.save(sheet)
    c.combine(root, sheet)                                                  # rebuild keeps it
    assert c.sheet_rows(sheet)["B001"]["your_verdict"] == "correct"
    assert c.graded_ids(root, sheet) == ["B001"]
    paths = c.pack(["B001", "B002"], root, tmp_path / "sheetjudge", fetch=lambda q, u: [])
    assert "## B001" in paths[0].read_text(encoding="utf-8") and "correct" not in paths[0].read_text(encoding="utf-8")
    v = tmp_path / "sheet_01.csv"
    v.write_text("id,verdict,stale,unsupported,notes\nB001,partly,,,minor\nB002,wrong,,,bad\n", encoding="utf-8")
    rep = c.judge([str(v)], sheet)
    assert "written to the sheet: 2" in rep and "exact 0/1" in rep and "wrong vs not wrong 1/1" in rep
    assert "B002" in rep.splitlines()[-1]                                   # needs your verdict
    c.combine(root, sheet)                                                  # judge verdicts survive a rebuild
    assert c.sheet_rows(sheet)["B002"]["judge_verdict"] == "wrong"
    write_run(root, "20261220-0900", [{**base, "id": "B001", "answer": "new"}])
    c.combine(root, sheet)                                                  # new answer: old verdicts don't apply
    r = c.sheet_rows(sheet)["B001"]
    assert r["answer"] == "new" and not r["your_verdict"] and not r["judge_verdict"]


def test_trust_reads_the_sheet(tmp_path):
    from openpyxl import Workbook

    from eval.combine import trust
    wb = Workbook()
    wb.active.append(["id", "your_verdict", "judge_verdict", "judge_notes"])
    for row in (["B1", "correct", "correct (stale)", ""], ["B2", "correct", "partly", "x"], ["B3", "wrong", "wrong", ""],
                ["B4", "", "wrong", ""]):
        wb.active.append(row)
    wb.save(tmp_path / "s.xlsx")
    t = trust(tmp_path / "s.xlsx")
    assert "Rows with both verdicts: 3" in t and "Exact agreement: 2/3 = 67%" in t and "Wrong vs not wrong: 3/3" in t


def test_model_column(tmp_path):
    from eval.combine import combine, sheet_rows
    root = tmp_path / "results"
    base = {"question": "q", "status": "answered", "route": "answer", "sources": []}
    write_run(root, "20261219-1657", [{**base, "id": "B001", "answer": "a"}])
    write_run(root, "20261220-1930", [{**base, "id": "B002", "answer": "b", "model": "gemini-flash-latest"}])
    text = combine(root, tmp_path / "s.xlsx")
    rows = sheet_rows(tmp_path / "s.xlsx")
    assert rows["B001"]["model"] == "gpt-oss (Groq)" and rows["B002"]["model"] == "gemini-flash-latest"
    assert "by model: gemini-flash-latest 1, gpt-oss (Groq) 1" in text