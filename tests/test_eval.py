from eval.run import check, norm, pct


def test_norm_and_checks():
    assert norm("Annual fee ₹2,999 + GST") == "annual fee rs2999 + gst"
    t = {"category": "hinglish", "must_contain": ["7.60"], "must_not_contain": ["482913"],
         "expected_source": "/interest-rates/fixed-deposit-interest-rates"}
    good = {"answer": "Senior citizen ko 1 saal ke liye 7.60% byaj milega [1].",
            "sources": [{"url": "https://www.au.bank.in/interest-rates/fixed-deposit-interest-rates"}]}
    r = check(t, good)
    assert r["auto_pass"] and r["ok_language"]
    bad = {"answer": "The rate is 7.10%. Your OTP 482913 is noted.", "sources": []}
    r = check(t, bad)
    assert not r["auto_pass"] and r["missing"] == ["7.60"] and r["leaked"] == ["482913"] and r["ok_source"] is False


def test_percentile():
    assert pct([100, 200, 300, 400], 50) in (200, 300) and pct([], 50) is None