from datetime import date

from ingest.chunking import TABLE_MAX, chunk_page, split_table

FD = "https://www.au.bank.in/interest-rates/fixed-deposit-interest-rates"
RATE_PAGE = """# Fixed Deposit Interest Rate for amounts lesser than ₹3 Crores

## 2. Senior Citizen Fixed Deposit Interest Rates (for amounts less than INR 3 Crore)

Applicable Interest Rates on Fixed Deposits w.e.f. 10th June, 2026
| Tenures | Interest Rates (Per annum) | Annualized Yield |
|---|---|---|
| 6 Months 1 Day to 12 Months | 6.85% | 7.03% |
| 12 Months 1 Day to 15 Months | 7.60% | 7.82% |

Apply now

## Terms and Conditions

""" + "\n\n".join(f"{i}. Interest rates are subject to periodic changes and depend on the booking date." for i in range(1, 30))


def test_table_kept_whole_with_its_date_caption_and_section():
    chunks = chunk_page(FD, "Check Current FD Interest Rates 2026 | AU Small Finance Bank", RATE_PAGE,
                        breadcrumb="Home > Interest Rates > Fixed Deposit Interest Rates", checked=date(2026, 12, 7))
    table = next(c for c in chunks if c.kind == "table")
    assert "12 Months 1 Day to 15 Months | 7.60%" in table.text and "10th June, 2026" in table.text
    assert "Senior Citizen" in table.heading
    assert table.effective_date == date(2026, 6, 10)
    assert table.header.splitlines()[0] == "Page: Check Current FD Interest Rates 2026"
    assert "Type: rates | Effective: 2026-06-10 | Checked: 2026-12-07" in table.header
    assert all("Apply now" not in c.text for c in chunks)


def test_long_text_split_between_paragraphs():
    chunks = [c for c in chunk_page(FD, "t", RATE_PAGE) if c.kind == "text"]
    assert len(chunks) >= 2 and all(len(c.text) <= 1600 for c in chunks)


def test_small_page_is_one_chunk():
    chunks = chunk_page("https://www.au.bank.in/personal-banking/x", "Small", "# Title\n\nShort page about a product.")
    assert len(chunks) == 1 and chunks[0].kind == "page"


def test_big_table_split_by_rows_header_repeated():
    rows = ["| Account | Fee |", "|---|---|"] + [f"| Account number {i} with a long name | ₹{i},000 |" for i in range(200)]
    parts = split_table("w.e.f. 1st Sep 2026", rows)
    assert len(parts) > 1
    for p in parts:
        assert len(p) <= TABLE_MAX and p.startswith("w.e.f. 1st Sep 2026\n| Account | Fee |\n|---|---|")
    assert sum(p.count("Account number") for p in parts) == 200


def test_blog_teasers_on_product_pages_are_dropped():
    from ingest.chunking import is_teaser
    assert is_teaser("Zenith⁺ Credit Card > AU Blogs > 4 Everyday Perks That Make the AU Laksya Credit Card Worth Carrying")
    assert is_teaser("AU ivy Salary Account > Blogs > What is Re-KYC?")
    assert is_teaser("Savings Account > Related Articles")
    assert not is_teaser("Zenith⁺ Credit Card > Things to know > Fees and charges")
    assert not is_teaser("Blogs about savings: how to plan")          # a real heading, not just 'Blogs'
    text = "# Zenith+ Credit Card\n\n## Fees and charges\n\nAnnual fee Rs 2,999.\n\n## AU Blogs\n\n### Laksya perks\n\nRead more"
    cs = chunk_page("https://www.au.bank.in/premium-banking/credit-cards/zenith-plus-credit-card", "Zenith+", text)
    assert all("Laksya" not in c.text for c in cs) and any("2,999" in c.text for c in cs)