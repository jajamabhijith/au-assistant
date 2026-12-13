"""Effective dates written on AU Bank's pages ('w.e.f. 10th June, 2026', 'w.e.f. 07-Dec-26', 'effective 01.09.2026')."""

import re
from datetime import date

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_LEAD = r"(?:w\.?\s?e\.?\s?f\.?|with\s+effect\s+from|effective(?:\s+from|\s+date)?)\s*[:\-]?\s*"
EFF_DATE = re.compile(_LEAD + r"(\d{1,2})\s*(?:st|nd|rd|th)?[\s\-]*(?:of\s+)?"
                      r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?[\s\-',]*(20\d\d|\d\d)\b", re.I)
EFF_NUM = re.compile(_LEAD + r"(\d{1,2})[./-](\d{1,2})[./-](20\d\d)", re.I)


def effective_date(text: str) -> date | None:
    """First effective date in the text, or None. Numeric dates are read in Indian order (day.month.year)."""
    try:
        m = EFF_DATE.search(text)
        if m:
            y = int(m.group(3))
            return date(y if y > 99 else 2000 + y, MONTHS[m.group(2)[:3].lower()], int(m.group(1)))
        m = EFF_NUM.search(text)
        if m:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        pass
    return None
