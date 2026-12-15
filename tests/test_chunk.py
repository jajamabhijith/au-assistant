from datetime import date

from ingest.chunk import drop_repeated_chunks, form_chunks, notice_languages, notice_topic, pdf_markdown
from ingest.chunking import chunk_page

N = "https://www.au.bank.in/notice-board-language/rtgs-neft-timings/"
F = "https://www.au.bank.in/pdfs/au-forms/loan-agreements/"


def test_pdf_title_replaces_old_heading():
    assert pdf_markdown("Rtgs neft timings (notice)", "# English (PDF)\n\n## Page 1\n\nText") == \
        "# Rtgs neft timings (notice)\n\n## Page 1\n\nText"


def test_notice_languages_grouped_by_topic():
    urls = [N + "English.pdf", N + "Hindi.pdf", N + "Kannada_B.pdf", "https://www.au.bank.in/pdf/x.pdf"]
    assert notice_languages(urls) == {"rtgs-neft-timings": ["Hindi", "Kannada"]}
    assert notice_topic(N + "English.pdf") == "rtgs-neft-timings"


def test_one_form_chunk_per_form_with_every_language_link():
    chunks = form_chunks([(1, F + "LAP-Agreement-tamil.pdf"), (2, F + "LAP-Agreement.pdf"), (3, F + "LAP-Agreement-Hindi.pdf")])
    assert len(chunks) == 1
    pid, c = chunks[0]
    assert pid == 2 and c.url == F + "LAP-Agreement.pdf" and c.kind == "form"     # English copy is the main link
    assert "Available in: English, Hindi, Tamil" in c.text
    assert f"Download (Tamil): {F}LAP-Agreement-tamil.pdf" in c.text
    assert c.header.startswith("Page: Lap agreement (form)\nPath: Forms > Loan agreements")


def test_pdf_chunks_use_known_type_and_document_date():
    text = pdf_markdown("Locker charges (PDF)", "# English (PDF)\n\n## Page 1\n\nLocker rent per year: Rs 2,000")
    c = chunk_page("https://www.au.bank.in/pdf/x.pdf", "Locker charges (PDF)", text, "PDF linked from: Safe Deposit Locker",
                   ctype="charges", effective=date(2026, 4, 5))[0]
    assert "Type: charges | Effective: 2026-04-05" in c.header and "Path: PDF linked from: Safe Deposit Locker" in c.header


def test_repeated_chunk_text_indexed_once():
    from ingest.chunking import Chunk
    a = Chunk(url="u1", title="T&C 2025", heading="", kind="text", text="Clause 1. The bank may  change fees.")
    b = Chunk(url="u2", title="T&C 2026", heading="", kind="text", text="clause 1. the bank may change fees.")
    c = Chunk(url="u2", title="T&C 2026", heading="", kind="text", text="Clause 2. New clause.")
    kept, dropped = drop_repeated_chunks([(1, a), (2, b), (2, c)])
    assert [x.url for _, x in kept] == ["u1", "u2"] and dropped == 1 and kept[1][1] is c


def test_garbled_text_detected():
    from ingest.pdf_text import garbled
    assert garbled("ఎయు విలువ / ఎయు మహిళ / ఎయు స�దేశ సేవింగ�్ ఖాతా ఎయు పా� టినం")
    assert garbled("\ue000\ue001\ue002 \ue003\ue004 \ue005\ue006 \uf0b7\uf0a7")      # icon-font characters
    assert not garbled("சேமிப்பு கணக்கு வட்டி விகிதம் 7%")                         # proper Tamil (vowel signs)
    assert not garbled("Fee: <= Rs 500; = 2% + GST; © AU Bank")
    assert not garbled("| Locker size | Rent (Rs) |\n|---|---|\n| Small | 2,000 |")
    assert not garbled("बचत खाता पर ब्याज दर 7.25% है")           # proper Hindi is fine
    assert not garbled("Annual fee: ₹2,999 + GST (waived on spends of ₹3 lakh).")


def test_language_only_document_listed_as_document():
    t = "https://www.au.bank.in/pdf/terms-and-conditions/"
    (_, c), = form_chunks([(1, t + "mitc-tamil.pdf"), (2, t + "mitc-hindi.pdf")])
    assert c.kind == "document" and c.text.startswith("Document: Mitc") and "Available in: Hindi, Tamil" in c.text


def test_same_rows_under_another_section_are_kept():
    from ingest.chunking import Chunk
    rows = "| 12 Months 1 Day to 15 Months | 7.60% | 7.82% |"
    green = Chunk(url="g", title="Green FD", heading="Green FD > 2) For Senior Citizen", kind="table", text=rows)
    fd = Chunk(url="f", title="FD rates", heading="FD Interest Rates > 2. Senior Citizen Fixed Deposit", kind="table", text=rows)
    tc1 = Chunk(url="t1", title="T&C", heading="General terms (PDF) > Page 3", kind="text", text="Clause 4.")
    tc2 = Chunk(url="t2", title="T&C", heading="Bank general terms (PDF) > Page 3", kind="text", text="Clause 4.")
    kept, dropped = drop_repeated_chunks([(1, green), (2, fd), (3, tc1), (4, tc2)])
    assert [c.url for _, c in kept] == ["g", "f", "t1"] and dropped == 1