from datetime import date

from ingest.report import family, rate_sections, slab_key, table_rates

FD = "Check Current FD Interest Rates 2026"
TABLE = ("| Tenures | Interest Rates (per annum) | Annualized Yield |\n|---|---|---|\n"
         "| 12 Months 1 Day to 15 Months | {r}% | 7.29% |\n| 6 Months 1 Day to 12 Months | 6.35% | - |")


def test_families_are_kept_apart():
    assert family(FD, "Fixed Deposit Interest Rate for amounts lesser than ₹3 Crores > 1.a) Domestic") == "Fixed deposit"
    assert family(FD, "Fixed Deposit Interest Rate ... > 2. Senior Citizen Fixed Deposit Interest Rates") == "Senior citizen FD"
    assert family(FD, "... > 1.b) Non-callable rates for Domestic/NRE/NRO") == "Non-callable FD"
    assert family("AU Green Fixed Deposit Interest Rates", "Planet First > 2) For Senior Citizen") == "Green FD"
    assert family("Fixed Deposit Rates for Bulk Investments", "Fixed Deposit Interest Rate for amount greater "
                  "than or equal to ₹3 Crores") == "Bulk FD (3 crore+)"
    assert family("Domestic nre nro retail fd rates (notice)", "Page 1") == "Fixed deposit"
    assert family("Holiday list", "Page 2") is None


def test_slab_keys_match_across_writing_styles():
    assert slab_key("12 Months 1 Day to 15 Months") == slab_key("12 months 1 day - 15 months") == "12 m 1 d to 15 m"
    assert slab_key("1 Yr to < 2 Yrs") == "1 y to < 2 y"


def test_table_rates_reads_rows_not_headers():
    rows = table_rates(TABLE.format(r="7.10"))
    assert [(k, r) for _, k, r in rows] == [("12 m 1 d to 15 m", 7.10), ("6 m 1 d to 12 m", 6.35)]


class Conn:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, sql, args=()):
        return self

    def fetchall(self):
        return self.rows


def test_conflicts_and_older_tables():
    page = "https://www.au.bank.in/interest-rates/fixed-deposit-interest-rates"
    notice = "https://www.au.bank.in/notice-board-language/domestic-nre-nro-retail-fd-rates/English.pdf"
    green = "https://www.au.bank.in/interest-rates/green-fd-interest-rates"
    rows = [
        (page, FD, "Fixed Deposit ... > 1.a) Domestic", date(2026, 9, 1), TABLE.format(r="7.10")),
        (notice, "Domestic nre nro retail fd rates (notice)", "Page 1", date(2026, 6, 10), TABLE.format(r="7.25")),
        (green, "AU Green Fixed Deposit Interest Rates", "Planet First > 1) Domestic", date(2026, 6, 10),
         TABLE.format(r="7.25")),                                 # different family: not a conflict
    ]
    conflicts, older = rate_sections(Conn(rows), 9)
    assert {(r["rate"], r["url"]) for r in conflicts["rows"]} == {("7.10%", page), ("7.25%", notice)}
    assert conflicts["rows"][0]["effective"] == "2026-09-01"     # newest first
    assert [r["url"] for r in older["rows"]] == [notice]


def test_only_meaningful_figures_count():
    from ingest.report import figures
    text = "86a joint bank account (notice)\nClause 1.144 and 44 days; rate 7.10% from 1 September 2026; fee ₹1,000"
    assert figures(text) == {"7.10%", "1september2026", "₹1000"}        # title, clause numbers, small numbers: ignored


def test_change_classes():
    from ingest.report import classify_change
    assert classify_change("T\nrate 7.00%", "T\nrate 7.10%", None, False) == "figures changed"
    assert classify_change("T\n" + "x " * 1000 + "7%", "T\n" + "x " * 50 + "8%", None, False) == \
        "large change - check extraction"
    assert classify_change("T\nRates  apply", "T\nRates apply", None, False) == "wording only"
    assert classify_change("T\nRates apply", "T\nRates apply now", None, True) == "re-extracted (parser updated)"
    assert classify_change("T\n7%", "T\n8%", True, False) == "re-extracted (same file, our parser)"