from core.answering.slabs import incremental_note, slab_notes, tenure_note, tenures

FD = [{"text": "| Tenures | Rate |\n|---|---|\n| 6 Months 1 Day to 12 Months | 6.35% |\n| 12 Months 1 Day to 15 Months | 7.10% |\n"
               "| 18 Months 1 Day to 24 Months | 7.00% |\n| 24 Months 1 Day to 30 Months | 7.10% |\n"
               "| 45 Months 1 Day to less than 60 Months | 6.75% |"}]
SB = [{"text": "| Balance Slab | Rate |\n|---|---|\n| INR 3 Lakhs to less than INR 5 Lakhs | 2.75% | Interest will be "
               "calculated on an incremental slab basis |"}]


def test_tenures():
    assert tenures("What interest rate on a 2 year FD (24 months)?") == [24]
    assert tenures("fd pe 1 saal ke liye") == [12] and tenures("RD for 18 months") == [18] and tenures("FD rates") == []


def test_tenure_note_names_the_right_slab():
    note = tenure_note("2 year FD", FD)
    assert "'18 Months 1 Day to 24 Months'" in note and "'24 Months 1 Day to 30 Months' starts AFTER 24" in note
    assert "'6 Months 1 Day to 12 Months'" in tenure_note("1 year FD", FD)
    assert tenure_note("FD for 60 months", FD) == ""            # 'less than 60' is not 'to 60'


def test_incremental_note_only_with_an_amount():
    assert "INCREMENTAL" in incremental_note("savings rate for a balance of 5 lakh", SB)
    assert incremental_note("savings account interest rate", SB) == ""
    assert slab_notes("weather", FD) == ""


def test_invented_phone_number_is_caught():
    from core.answering.answer import unsupported
    src = [{"header": "", "text": "Call 1800 1200 1200 or 1800 26 66677.", "url": "u"}]
    assert unsupported("Call 1800 1200 1500 [S1]", src, "")[0] == "1800 1200 1500"
    assert unsupported("Call 1800 1200 1200 or 1800 26 66677 [S1]", src, "") == []