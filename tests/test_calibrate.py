from eval.calibrate import gate, table


def test_gate_and_table():
    assert gate(0.7, False, False, 0.65) and not gate(0.5, False, False, 0.65) and gate(0.5, True, False, 0.65)
    assert not gate(0.5, True, False, 0.65, use_keywords=False) and gate(0.1, False, True, 0.9)
    rows = [{"group": "answerable", "best": 0.70, "kw": False, "across": False},
            {"group": "answerable", "best": 0.66, "kw": False, "across": False},
            {"group": "unanswerable", "best": 0.58, "kw": False, "across": False},
            {"group": "unanswerable", "best": 0.64, "kw": True, "across": False}]
    lines, best_t = table(rows, 0.60)
    assert best_t == 0.65 and any("← current" in x for x in lines)