from ingest.extract import extract_page

PAGE = """<html><head><script type="application/ld+json">
{"@type": "BreadcrumbList", "itemListElement": [{"position": 2, "name": "Credit Cards"}, {"position": 1, "name": "Home"}]}
</script></head><body><main>
<div class="cmp-experiencefragment--header"><a>TOP SEARCHES</a><a>Popular Searches</a></div>
<h1>Zenith+ Credit Card</h1><p>A premium card.</p>
<div class="popupModule"><h3>Airport lounges</h3><p>16 domestic and 16 international visits a year.</p></div>
<table><tr><td>Fee</td><td>Amount</td></tr><tr><td>Joining</td><td>₹4,999</td></tr></table>
<button>Apply now</button><form><input name="x"></form>
<div class="cmp-experiencefragment--footer">Important Links</div>
</main></body></html>"""


def test_extract_keeps_content_popups_and_tables():
    md, info = extract_page("https://www.au.bank.in/personal-banking/credit-cards/zenith-plus", PAGE)
    assert "16 domestic and 16 international" in md                  # pop-up kept
    assert "| Fee | Amount |\n|---|---|\n| Joining | ₹4,999 |" in md   # first row = header
    assert "TOP SEARCHES" not in md and "Important Links" not in md   # header/footer removed
    assert "Apply now" not in md
    assert info["breadcrumb"] == "Home > Credit Cards" and info["popups"] == 1 and info["tables"] == 1


FEE_PAGE = """<html><body><main>
<ul><li data-service-id="au-ivy">AU ivy Savings Account</li></ul>
<div class="servicefeesaccordion__content-wrapper" data-service-id="au-ivy">
  <div class="servicefeesaccordion__accordion-item">
    <div class="servicefeesaccordion__accordion-title">Debit Card</div>
    <table><tr><td>Particulars</td><td>Charges</td></tr><tr><td>Annual Fees</td><td>Nil</td></tr></table>
  </div>
</div></main></body></html>"""


def test_fee_page_tables_named_by_account():
    md, _ = extract_page("https://www.au.bank.in/service-fee", FEE_PAGE)
    assert "## AU ivy Savings Account - Service Fees and Charges" in md
    assert "### AU ivy Savings Account: Debit Card" in md
    assert "| Annual Fees | Nil |" in md
