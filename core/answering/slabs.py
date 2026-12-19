"""
Slab logic computed in code (Day 3, eval run 3): the model kept merging tenure slabs ('exactly 12 months
(i.e. 12 Months 1 Day to 15 Months)') and applying one balance slab's rate to a whole balance. So the code finds
the facts and states them in the model's instructions:

  tenure note       the question names a tenure ('1 year', '2 saal', '24 months') -> which slab label in the
                    SOURCES contains exactly N months, and which one starts after N months
  incremental note  the question gives an amount ('5 lakh', '₹2,00,000') and a source table is 'incremental'
                    -> each slab's rate applies only to the part of the balance within that slab
"""

import re

TENURE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(years?|yrs?|saal|sal|varsh|वर्ष|साल|months?|mahine|mahina|mahino|महीने|महीना|mon)\b", re.I)
YEAR_WORDS = {"year", "years", "yr", "yrs", "saal", "sal", "varsh", "वर्ष", "साल"}
AMOUNT = re.compile(r"\d+(?:\.\d+)?\s*(lakhs?|lacs?|crores?|cr)\b|₹\s*[\d,]{4,}|\brs\.?\s*[\d,]{4,}|\binr\s*[\d,]{4,}",
                    re.I)


def tenures(text: str) -> list[int]:
    """'2 year FD (24 months)' -> [24]; '1 saal' -> [12]; '18 months' -> [18]. Distinct, in order."""
    out = []
    for n, unit in TENURE.findall(text or ""):
        months = float(n) * 12 if unit.lower() in YEAR_WORDS else float(n)
        if months.is_integer() and 1 <= months <= 240 and int(months) not in out:
            out.append(int(months))
    return out


def slab_labels(sources: list[dict]) -> list[str]:
    """First cells of table rows that look like tenure slabs ('18 Months 1 Day to 24 Months')."""
    labels = []
    for s in sources:
        for line in (s.get("text") or "").splitlines():
            if line.startswith("|"):
                cell = line.strip("|").split("|")[0].strip()
                if re.search(r"\bto\b", cell, re.I) and re.search(r"month|day|year", cell, re.I) and cell not in labels:
                    labels.append(cell)
    return labels


def tenure_note(question: str, sources: list[dict]) -> str:
    notes = []
    labels = slab_labels(sources)
    for n in tenures(question)[:2]:
        ends = [lab for lab in labels if re.search(rf"\bto\s+(less\s+than\s+)?{n}\s*months?\s*$", lab, re.I)
                and not re.search(r"less\s+than", lab, re.I)]
        starts = [lab for lab in labels if re.match(rf"^\s*{n}\s*months?\s+1\s*days?\b", lab, re.I)]
        if ends or starts:
            part = f"TENURE NOTE (computed from the SOURCES): exactly {n} months"
            if ends:
                part += f" falls in the slab '{ends[0]}' - give that slab's rate from each table as THE answer"
            if starts:
                part += (f"; the slab '{starts[0]}' starts AFTER {n} months and does NOT contain exactly {n} months "
                         f"(mention it only as the next slab, never call it the {n}-month rate)")
            notes.append(part + ".")
    return "\n".join(notes)


def incremental_note(question: str, sources: list[dict]) -> str:
    if not AMOUNT.search(question or ""):
        return ""
    if not any(re.search(r"incremental", s.get("text") or "", re.I) for s in sources):
        return ""
    return ("SLAB NOTE (computed from the SOURCES): the balance-slab table says interest is calculated on an "
            "INCREMENTAL slab basis - each slab's rate applies only to the part of the balance that falls within "
            "that slab. Split the user's amount across the slabs exactly like the example in the SOURCES; never "
            "apply one slab's rate to the whole balance.")


DAYS_Q = re.compile(r"(\d{1,4})\s*(days?|din|दिन)\b", re.I)
MONTH_DAYS = 30.4375                                  # average month; boundaries within BOUNDARY_DAYS get a caution
BOUNDARY_DAYS = 4


def label_days(side: str) -> float | None:
    """'30 Months 1 Day' -> 914.1; '1 Month 15 Days' -> 45.4; '7 Days' -> 7; '5 Years' -> 1826."""
    m = re.findall(r"(\d+)\s*(years?|months?|days?)", side, re.I)
    if not m:
        return None
    total = 0.0
    for n, unit in m:
        u = unit.lower()
        total += int(n) * (365.25 if u.startswith("year") else MONTH_DAYS if u.startswith("month") else 1)
    return total


def days_note(question: str, sources: list[dict]) -> str:
    """Dec 19 re-run (B336): '1000 days' was answered from the 24-30 month slab; 1000 days is ~32.9 months, in
    '30 Months 1 Day to 36 Months'. Days are converted here, in code."""
    notes = []
    labels = slab_labels(sources)
    for n in dict.fromkeys(int(x) for x, _ in DAYS_Q.findall(question or "")):
        for lab in labels:
            parts = re.split(r"\s+to\s+(?:less\s+than\s+)?", lab, flags=re.I)
            if len(parts) != 2:
                continue
            lo, hi = label_days(parts[0]), label_days(parts[1])
            if lo is None or hi is None or not lo - 1 <= n <= hi:     # -1: 'N Months 1 Day' follows 'N Months'
                continue
            note = (f"TENURE NOTE (computed from the SOURCES): {n} days is about {n / MONTH_DAYS:.1f} months, which falls "
                    f"in the slab '{lab}' - give that slab's rate from each table as THE answer.")
            fuzzy = [b for b, side in ((lo, parts[0]), (hi, parts[1])) if re.search(r"month|year", side, re.I)]
            if any(abs(n - b) <= BOUNDARY_DAYS for b in fuzzy):          # month edges depend on the calendar
                note += (" It is within a few days of the slab's edge, so add that the exact slab depends on the "
                         "deposit's dates and the bank confirms it.")
            notes.append(note)
            break
    return "\n".join(notes[:2])


def slab_notes(question: str, sources: list[dict]) -> str:
    notes = [n for n in (tenure_note(question, sources), days_note(question, sources), incremental_note(question, sources)) if n]
    return ("\n\n" + "\n".join(notes)) if notes else ""