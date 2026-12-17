from core.retrieval.ranking import MAX_PER_DOC, name_matches, names_product, priority, rrf, segment_penalty, select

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


def test_bulk_and_business_pages_demoted_unless_asked():
    from core.retrieval.ranking import segment_penalty
    bulk = {"url": "https://www.au.bank.in/interest-rates/bulk-fixed-deposit-interest-rates", "title": "FD Rates for Bulk",
            "heading": ""}
    biz = {"url": "https://www.au.bank.in/personal-banking/digital-banking/au-0101-business-app/faqs",
           "title": "AU 0101 Business App FAQs", "heading": ""}
    retail = {"url": "https://www.au.bank.in/interest-rates/fixed-deposit-interest-rates", "title": "FD rates", "heading": ""}
    assert segment_penalty(bulk, "FD interest rate for 1 year") < 1 == segment_penalty(retail, "FD interest rate for 1 year")
    assert segment_penalty(bulk, "FD rate for 5 crore") == 1
    assert segment_penalty(biz, "NEFT daily limit on the app") < 1 and segment_penalty(biz, "business app NEFT limit") == 1


def test_green_fd_demoted_unless_asked():
    from core.retrieval.ranking import segment_penalty
    green = {"url": "https://www.au.bank.in/interest-rates/green-fd-interest-rates", "title": "AU Green FD rates", "heading": ""}
    assert segment_penalty(green, "2 year FD rate") < 1 and segment_penalty(green, "green FD rate for 2 years") == 1


def test_fcnr_tables_only_when_asked():
    fcnr = {"url": "https://www.au.bank.in/interest-rates/au-fcnr", "title": "AU FCNR Deposit Interest Rates",
            "heading": "Applicable Interest Rates"}
    regular = {"url": "https://www.au.bank.in/interest-rates/fd", "title": "Fixed Deposit Interest Rates",
               "heading": "1.a) Domestic & NRE/NRO Retail Fixed Deposits"}
    assert segment_penalty(fcnr, "2 year FD rate") < 1.0
    assert segment_penalty(fcnr, "FCNR deposit rate in USD") == 1.0
    assert segment_penalty(fcnr, "FD rates for NRI") == 1.0
    assert segment_penalty(regular, "2 year FD rate") == 1.0          # 'NRE/NRO' in a heading is not FCNR


def _c(cid, url, heading, kind="table", ctype="rates", title=""):
    return {"id": cid, "url": url, "title": title, "heading": heading, "kind": kind, "content_type": ctype}


def test_unasked_variant_tables_are_left_out():
    fd = "https://www.au.bank.in/interest-rates/fixed-deposit-interest-rates"
    chunks = {
        1: _c(1, fd, "FD rates > 1.a) Domestic, NRE & NRO Retail Fixed Deposit Interest Rates"),
        2: _c(2, fd, "FD rates > 1.b) Non-callable rates for Domestic/NRE/NRO Retail"),
        3: _c(3, fd, "FD rates > 3. For Domestic, NRE & NRO Retail Monthly Payout Fixed Deposits"),
        4: _c(4, "https://www.au.bank.in/interest-rates/green-fd-interest-rates", "Planet First > 1) Domestic",
              title="AU Green Fixed Deposit Interest Rates"),
        5: _c(5, "https://www.au.bank.in/interest-rates", "Bank Interest Rates", kind="text"),
    }
    fused = {1: 0.03, 2: 0.03, 3: 0.03, 4: 0.05, 5: 0.02}
    assert {c for c, _ in select(chunks, fused, "2 year FD interest rate", 8)} == {1, 5}
    assert 2 in {c for c, _ in select(chunks, fused, "non-callable FD rate 2 years", 8)}
    assert 3 in {c for c, _ in select(chunks, fused, "monthly payout FD rate", 8)}
    assert 4 in {c for c, _ in select(chunks, fused, "green FD rate", 8)}


def test_variant_kept_when_no_plain_table():
    chunks = {4: _c(4, "https://www.au.bank.in/interest-rates/green-fd-interest-rates", "Planet First > 1) Domestic",
                    title="AU Green Fixed Deposit Interest Rates")}
    assert [c for c, _ in select(chunks, {4: 0.05}, "2 year FD rate", 8)] == [4]


def test_variant_rate_notices_are_left_out_too():
    fd = "https://www.au.bank.in/interest-rates/fixed-deposit-interest-rates"
    nb = "https://www.au.bank.in/notice-board-language/"
    chunks = {
        1: _c(1, fd, "FD rates > 1.a) Domestic, NRE & NRO Retail Fixed Deposit Interest Rates"),
        6: _c(6, nb + "domestic-non-callable-retail-fd-rates/English.pdf", "", kind="page", ctype="support",
              title="Domestic non callable retail fd rates (notice)"),
        7: _c(7, nb + "retail-fd-monthly-discounted-rates/English.pdf", "Page 1", kind="text", ctype="support",
              title="Retail fd monthly discounted rates (notice)"),
        8: _c(8, nb + "domestic-nre-nro-retail-fd-rates/English.pdf", "Page 1", kind="text", ctype="support",
              title="Domestic nre nro retail fd rates (notice)"),
    }
    fused = {1: 0.03, 6: 0.02, 7: 0.02, 8: 0.02}
    assert {c for c, _ in select(chunks, fused, "2 year FD interest rate", 8)} == {1, 8}
    assert 7 in {c for c, _ in select(chunks, fused, "monthly payout FD rates", 8)}


def test_business_pages_left_out_of_retail_questions():
    sup = "https://www.au.bank.in/support/contact-us/"
    chunks = {
        1: _c(1, sup + "business/accounts/update-account-details/how-do-i-update-my-mobile-number",
              "How do I update my mobile number?", kind="text", ctype="support"),
        2: _c(2, sup + "retail/accounts/update-account-details/how-can-i-update-my-mobile-number",
              "How can I update my mobile number?", kind="text", ctype="support"),
        3: _c(3, "https://www.au.bank.in/content-fragmnets/pdf/service-fees/current-account/vyapar.pdf",
              "IMPS charges", kind="text", ctype="charges"),
        4: _c(4, sup + "retail/accounts/x", "Refund within 2 business days", kind="text", ctype="support"),
    }
    fused = {1: 0.05, 2: 0.03, 3: 0.03, 4: 0.01}
    got = {c for c, _ in select(chunks, fused, "update the mobile number linked to my account", 8)}
    assert 1 not in got and {2, 4} <= got                  # 'business days' is not a business page
    assert 3 in got                                        # no retail charges chunk -> kept
    assert 1 in {c for c, _ in select(chunks, fused, "update mobile number for my business account", 8)}
    assert 3 in {c for c, _ in select(chunks, fused, "IMPS charges on a current account", 8)}


def test_topic_search_boosts_the_topics_main_page():
    from core.retrieval.ranking import is_hub
    from core.retrieval.search import query_words
    hub = _c(1, "https://www.au.bank.in/personal-banking/term-deposits/fixed-deposits", "AU Fixed Deposits",
             kind="text", ctype="product", title="Fixed Deposit Account")
    niche = _c(2, "https://www.au.bank.in/personal-banking/term-deposits/covid-shield-deposit", "Covid Shield",
               kind="text", ctype="product", title="COVID Shield Deposit")
    words = set(query_words("FD"))
    assert is_hub(hub, words) and not is_hub(niche, words)
    fused = {1: 0.02, 2: 0.03}
    assert [c for c, _ in select({1: hub, 2: niche}, fused, "What does AU Bank say about FD?", 8, topic_words=words)][0] == 1
    assert [c for c, _ in select({1: hub, 2: niche}, fused, "What does AU Bank say about FD?", 8)][0] == 2   # no topic: unchanged