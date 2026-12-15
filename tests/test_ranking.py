from core.retrieval.ranking import MAX_PER_DOC, name_matches, names_product, priority, rrf, select

FEE = "https://www.au.bank.in/service-fee"


def fee(account, kind="table"):
    return {"url": FEE, "title": "Service Fee", "kind": kind, "content_type": "charges",
            "heading": f"{account} - Service Fees and Charges > {account}: Eligibilty Criteria"}


def page(path, title, ctype="product", kind="text", heading="x"):
    return {"url": "https://www.au.bank.in" + path, "title": title, "kind": kind, "content_type": ctype, "heading": heading}


def test_name_matching():
    q = "What's the minimum balance for the AU Digital Savings Account?"
    assert name_matches("AU Digital Savings Account", q)
    assert not name_matches("AU BSBDA Savings Account", q)
    assert not name_matches("Digital Current Account", q)            # account type must agree
    assert not name_matches("Savings Account", q)                    # nothing specific
    assert name_matches("Altura Credit Card", "Compare the Altura and Vetta credit cards")
    assert name_matches("AU Zenith+ Savings Account", "zenith+ debit card fee")
    assert not name_matches("AU ivy Salary Account", "ivy savings account debit card fee")


def test_product_page_matched_by_url():
    c = page("/personal-banking/savings-account/digital-savings-account", "Open Zero Balance Account Online")
    assert names_product(c, "minimum balance for the AU Digital Savings Account?")


def test_rate_table_beats_terms_and_blog():
    q = "What interest rate does AU Bank give on a 2 year (24 months) FD?"
    table = page("/interest-rates/fixed-deposit-interest-rates", "FD rates", "rates", "table", "X > 1.a) Retail")
    terms = page("/interest-rates/fixed-deposit-interest-rates", "FD rates", "rates", "text", "X > Terms and Conditions")
    blog = page("/blogs/fd", "blog", "blog")
    assert priority(table, q) > priority(terms, q) > priority(blog, q)


def test_other_accounts_pushed_down_when_one_is_named():
    q = "minimum balance for the AU Digital Savings Account"
    named = {"AU Digital Savings Account"}
    assert priority(fee("AU Digital Savings Account"), q, named) > 2 * priority(fee("AU BSBDA Savings Account"), q, named)


def test_rrf_rewards_agreement():
    fused = rrf(["a", "b", "c"], ["b", "a", "d"])
    assert fused["a"] == fused["b"] > fused["c"] == fused["d"]


def test_select_caps_per_document_but_counts_fee_accounts_separately():
    chunks = {i: fee("AU ivy Savings Account") for i in range(6)}
    chunks.update({10 + i: fee(f"AU Account {i}") for i in range(6)})
    fused = {cid: 1.0 - cid / 100 for cid in chunks}
    picked = [cid for cid, _ in select(chunks, fused, "debit card annual fee", k=6)]
    assert sum(1 for c in picked if c < 10) == MAX_PER_DOC and len(picked) == 6


def test_pdf_suffix_does_not_block_the_name_boost():
    from core.retrieval.ranking import names_product, product_name
    c = {"url": "https://www.au.bank.in/pdf/ivy-salary/au-ivy-golf.pdf", "title": "Au ivy golf (PDF)", "heading": ""}
    assert product_name(c) == "Au ivy golf" and names_product(c, "Ivy debit card golf benefit")