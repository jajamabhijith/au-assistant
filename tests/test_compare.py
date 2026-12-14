from ingest.compare import fact_lines, new_facts, numbers, verdict

PAGE = """# AU Zenith+ Credit Card
Annual fee of Rs. 4,999 waived on spends of Rs. 8,00,000 in a year.
Get 16 complimentary airport lounge visits every year across domestic airports."""


def test_numbers_are_normalised():
    assert numbers("Fee ₹ 2,000 or Rs.2000, interest 16 % p.a., step 3") == {"2000", "16%"}


def test_short_lines_and_page_headings_are_not_facts():
    assert fact_lines("## Page 2\n\nFeatures\nGet unlimited golf rounds at partner courses across India every month") == [
        "Get unlimited golf rounds at partner courses across India every month"]


def test_same_content_adds_nothing():
    f = new_facts("Annual fee Rs 4999 waived on spends of Rs 800000 in a year.", PAGE)
    assert f["numbers"] == [] and f["lines"] == [] and verdict(f) == "nothing new"


def test_new_numbers_and_lines_are_found():
    f = new_facts(PAGE + "\nForex markup of 0.99% on all international transactions made using this card abroad.", PAGE)
    assert f["numbers"] == ["0.99%"] and len(f["lines"]) == 1 and verdict(f) == "adds a little"