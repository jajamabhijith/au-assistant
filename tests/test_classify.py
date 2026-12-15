import pytest

from core.common.classify import content_type

R = "https://www.au.bank.in"


@pytest.mark.parametrize("path,expected", [
    ("/blogs/benefits-of-fixed-deposits-for-senior-citizens", "blog"),
    ("/interest-rates/fixed-deposit-interest-rates", "rates"),
    ("/service-fee", "charges"),
    ("/schedule-of-charges-for-fastag", "charges"),
    ("/term-deposits-faq", "support"),
    ("/support/contact-us/retail/accounts/debit-card-management/what", "support"),
    ("/au-small-finance-bank-and-fincare-small-finance-bank-merger", "legacy"),
    ("/officially-valid-documents-for-kyc", "policy"),
    ("/personal-banking/credit-cards/altura-credit-card", "product"),
    ("/personal-banking/insurance/life-insurance", "partner product"),
])
def test_content_type(path, expected):
    assert content_type(R + path) == expected
