from datetime import date

import pytest

from core.common.dates import effective_date


@pytest.mark.parametrize("text,expected", [
    ("Applicable Interest Rates on Fixed Deposits w.e.f. 10th June, 2026", date(2026, 6, 10)),
    ("Applicable Interest Rates on Fixed Deposit w.e.f. 07-Dec-26", date(2026, 12, 7)),
    ("w.e.f 8th June 2024", date(2024, 6, 8)),
    ("effective 1st Oct'2026", date(2026, 10, 1)),
    ("with effect from 01.09.2026", date(2026, 9, 1)),
    ("Effective date: 7 Dec 2026", date(2026, 12, 7)),
    ("w.e.f. 1st September, 2026", date(2026, 9, 1)),
])
def test_found(text, expected):
    assert effective_date(text) == expected


@pytest.mark.parametrize("text", ["No date here", "Call us in June 2026", "w.e.f. 31.02.2026"])
def test_not_found(text):
    assert effective_date(text) is None
