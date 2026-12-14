import pytest

from ingest.discover import classify, parse_sitemap
from ingest.scope import scope_for

URLSET = b"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://www.au.bank.in/personal-banking/savings-account</loc><lastmod>2026-11-30T10:00:00Z</lastmod></url>
  <url><loc>https://www.au.bank.in/interest-rates/fixed-deposit-interest-rates</loc></url>
  <url><loc>https://www.au.bank.in/personal-banking/savings-account</loc></url>
  <url><loc>https://www.au.bank.in/docs/schedule-of-charges.pdf</loc></url>
</urlset>"""
INDEX = b"""<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap><loc>https://www.au.bank.in/sitemap-1.xml</loc></sitemap>
</sitemapindex>"""


def test_parse_urlset_and_classify():
    urls, children = parse_sitemap(URLSET, "sitemap.xml")
    assert len(urls) == 4 and children == []
    pages = classify(urls)
    assert len(pages) == 3                                    # duplicate removed
    sa = next(p for p in pages if p["url"].endswith("/savings-account"))
    assert sa["scope"] == "include" and sa["section"] == "personal-banking" and sa["lastmod"].year == 2026
    assert next(p for p in pages if p["url"].endswith(".pdf"))["kind"] == "pdf"
    assert next(p for p in pages if "interest-rates" in p["url"])["content_type"] == "rates"


def test_parse_sitemap_index():
    urls, children = parse_sitemap(INDEX, "sitemap.xml")
    assert urls == [] and children == ["https://www.au.bank.in/sitemap-1.xml"]


R = "https://www.au.bank.in"


@pytest.mark.parametrize("path,scope", [
    ("/personal-banking/credit-cards/altura-credit-card", "include"),
    ("/interest-rates/fixed-deposit-interest-rates", "include"),
    ("/service-fee", "include"),
    ("/support/contact-us/retail/accounts/debit-card-management/what", "include"),
    ("/blogs/benefits-of-fixed-deposits-for-senior-citizens", "low"),
    ("/personal-banking/credit-cards/festive-cashback-offer", "low"),
    ("/hi/personal-banking/savings-account", "exclude"),
    ("/investor-relations/financial-results", "exclude"),
    ("/careers", "exclude"),
    ("/apply-now/savings-account", "exclude"),
    ("/about-us/grievance-redressal-policy", "include"),     # Dec 6: about-us is included
    ("/au-forms", "include"),                                 # Dec 6: customer forms library
    ("/research/economic-outlook", "exclude"),
    ("/business-banking/msme-segment-loans", "include"),          # 'egm' inside 'segment' is not an EGM page
    ("/support/transaction-error-refund", "include"),
])
def test_scope(path, scope):
    assert scope_for(R + path)[0] == scope