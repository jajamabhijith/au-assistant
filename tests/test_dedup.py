from ingest.dedup import find_aliases, find_same_text, is_covered, main_copy

S = "https://www.au.bank.in"


def row(url, kind="html", scope="include", redirect_to=None, h="x"):
    return {"id": 0, "url": S + url, "kind": kind, "scope": scope, "redirect_to": redirect_to, "content_hash": h}


def test_alias_points_to_target_we_have():
    rows = [row("/old-name", redirect_to=S + "/new-name/"), row("/new-name"), row("/gone", redirect_to=S + "/elsewhere")]
    assert find_aliases(rows) == {S + "/old-name": S + "/new-name"}


def test_main_copy_prefers_web_page_include_and_short_url():
    a = row("/pdfs/guide.pdf", kind="pdf")
    b = row("/blogs/guide-explained", scope="low")
    c = row("/cards/guide-explained-in-detail")
    d = row("/cards/guide")
    assert main_copy([a, b, c, d]) is d


def test_same_text_groups_identical_hashes_only():
    rows = [row("/pdf/ivy/priority-pass-guide.pdf", kind="pdf", h="h1"),
            row("/pdf/ivy-debit-card/priority-pass-guide.pdf", kind="pdf", h="h1"),
            row("/other", h="h2")]
    assert find_same_text(rows, set()) == {S + "/pdf/ivy-debit-card/priority-pass-guide.pdf": S + "/pdf/ivy/priority-pass-guide.pdf"}


def test_covered_is_conservative():
    assert is_covered({"numbers": [], "lines": ["one line"], "lines_total": 20})
    assert not is_covered({"numbers": ["1500"], "lines": [], "lines_total": 20})       # a new fee: keep the PDF
    assert not is_covered({"numbers": [], "lines": ["a", "b"], "lines_total": 20})


def test_same_pdf_under_two_names_matches():
    from ingest.dedup import body_hash
    a = "# General terms conditions (PDF)\n\n## Page 1\n\nTerms text"
    b = "# Bank general terms and conditions (PDF)\n\n## Page 1\n\nTerms text"
    assert body_hash(a) == body_hash(b) != body_hash(a + " changed")