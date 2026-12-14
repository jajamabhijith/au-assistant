import io

import pytest

from core.providers.ocr_tesseract import TesseractOCR
from ingest.pdf_text import looks_scanned, pdf_to_markdown, to_markdown
from ingest.pdf_types import decide, pdf_type
from ingest.pdfs import safe_url

R = "https://www.au.bank.in/content/dam/au/pdfs/"


@pytest.mark.parametrize("name,expected", [
    ("Schedule-of-Charges-Current-Account.pdf", "charges"),
    ("MITC-Credit-Card.pdf", "key facts / MITC"),
    ("kfs-personal-loan.pdf", "key facts / MITC"),
    ("FD-Interest-Rates-Archive.pdf", "rates"),
    ("corporate-governance-report.pdf", "disclosures / reports"),    # "rate" inside "corporate" must not count
    ("au_csr_policy.pdf", "corporate policy"),
    ("Grievance-Redressal-Policy.pdf", "customer policy / code"),
    ("Royale TnC.pdf", "terms & conditions"),
    ("account-opening-form.pdf", "forms"),
    ("q2-fy26-earnings-presentation.pdf", "investor / disclosures"),
])
def test_pdf_type(name, expected):
    assert pdf_type(R + name) == expected


N = "https://www.au.bank.in/notice-board-language/rtgs-neft-timings/"


@pytest.mark.parametrize("url,expected,scope", [
    (N + "English.pdf", "customer notice", "include"),
    (N + "Punjabi.pdf", "notice (other language)", "exclude"),
    ("https://www.au.bank.in/pdfs/au-forms/loan-agreements/LAP-Agreement-tamil.pdf", "forms", "catalogue"),
    ("https://www.au.bank.in/pdfs/au-forms/customer-service-forms/fee-reversal-request.pdf", "forms", "catalogue"),
    ("https://www.au.bank.in/pdfs/press-release/2025/au-raises-770-crore-capital.pdf", "investor / disclosures", "exclude"),
    ("https://www.au.bank.in/pdf/Domestic-airport-lounge-list.pdf", "lounge list", "include"),
    ("https://www.au.bank.in/pdf/market-insights-and-investment-strategy/aug_2023.pdf", "market commentary", "exclude"),
    ("https://www.au.bank.in/pdf/terms-and-conditions/Royale-Trade-20261.pdf", "terms & conditions", "include"),
    ("https://www.au.bank.in/pdf/nps-vatsalya/nps-vatsalya-faqs.pdf", "customer FAQ", "include"),
    ("https://www.au.bank.in/pdfs/au-bank-cms-tc-1-oct-20.pdf", "terms & conditions", "include"),
    ("https://www.au.bank.in/https:/uidai.gov.in/List_of_Supporting_Document.pdf", "other website", "exclude"),
])
def test_folder_rules(url, expected, scope):
    assert pdf_type(url) == expected and decide(url)["scope"] == scope


def test_notice_title_comes_from_folder():
    assert decide(N + "English.pdf")["title"] == "Rtgs neft timings (notice)"


def test_decide_keeps_only_useful_types():
    assert decide(R + "Schedule-of-Charges.pdf")["scope"] == "include"
    assert decide(R + "Schedule-of-Charges.pdf")["content_type"] == "charges"
    assert decide(R + "account-opening-form.pdf")["scope"] == "catalogue"
    assert decide(R + "Royale%20TnC.pdf")["title"] == "Royale tnc (PDF)"


def test_safe_url_keeps_existing_encoding():
    assert safe_url(R + "Royale TnC.pdf").endswith("Royale%20TnC.pdf")
    assert safe_url(R + "Royale%20TnC.pdf").endswith("Royale%20TnC.pdf")      # not %2520


def test_scanned_detection():
    assert looks_scanned(["", " ", "x"]) and looks_scanned([])
    assert not looks_scanned(["word " * 40])


def test_markdown_has_page_sections():
    md = to_markdown("Fee schedule (PDF)", ["Cheque book   Rs 100\n\n\n\nDD   Rs 50", "", "ATM   Free"])
    assert md == "# Fee schedule (PDF)\n\n## Page 1\n\nCheque book   Rs 100\n\nDD   Rs 50\n\n## Page 3\n\nATM   Free"


def _make_pdf(text: str | None) -> bytes:
    """A one-page PDF with a text layer (text) or only an image of the text (text=None: 'scanned')."""
    import pypdfium2 as pdfium
    from PIL import Image, ImageDraw, ImageFont
    if text is not None:
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
        w = PdfWriter()
        page = w.add_blank_page(612, 792)
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                                 NameObject("/BaseFont"): NameObject("/Helvetica")})
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
        stream = DecodedStreamObject()
        stream.set_data(("BT /F1 10 Tf 50 700 Td (" + text + ") Tj ET").encode())
        page[NameObject("/Contents")] = w._add_object(stream)
        buf = io.BytesIO()
        w.write(buf)
        return buf.getvalue()
    img = Image.new("RGB", (1700, 600), "white")
    d = ImageDraw.Draw(img)
    try:
        f = ImageFont.truetype("DejaVuSans.ttf", 48)
    except OSError:
        f = ImageFont.load_default()
    d.text((60, 80), "Schedule of Charges", fill="black", font=f)
    d.text((60, 220), "Cheque book issue    Rs 100", fill="black", font=f)
    d.text((60, 360), "Demand draft    Rs 50", fill="black", font=f)
    doc = pdfium.PdfDocument.new()
    pdf_img = pdfium.PdfImage.new(doc)
    pdf_img.set_bitmap(pdfium.PdfBitmap.from_pil(img))
    w, h = 1700 * 72 / 200, 600 * 72 / 200
    pdf_img.set_matrix(pdfium.PdfMatrix().scale(w, h))
    page = doc.new_page(w, h)
    page.insert_obj(pdf_img)
    page.gen_content()
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_text_pdf_uses_text_layer():
    md, info = pdf_to_markdown(_make_pdf(" ".join(["interest"] * 40)), "Rates (PDF)")
    assert info["method"] == "text" and "interest interest" in md


def test_scanned_pdf_without_ocr_is_flagged():
    _, info = pdf_to_markdown(_make_pdf(None), "Fees (PDF)", ocr=None)
    assert info["method"] == "scanned, no OCR"


def test_scanned_pdf_with_fake_ocr():
    class FakeRun:
        def __call__(self, cmd, input, capture_output, timeout):
            assert input.startswith(b"\x89PNG") and "--psm" in cmd
            return type("R", (), {"returncode": 0, "stdout": b"Cheque book issue Rs 100", "stderr": b""})()
    md, info = pdf_to_markdown(_make_pdf(None), "Fees (PDF)", ocr=TesseractOCR(runner=FakeRun()))
    assert info["method"] == "ocr" and "Cheque book issue Rs 100" in md


def test_real_tesseract_if_installed():
    import shutil
    if not shutil.which("tesseract"):
        pytest.skip("tesseract not installed")
    md, info = pdf_to_markdown(_make_pdf(None), "Fees (PDF)", ocr=TesseractOCR())
    assert info["method"] == "ocr" and "Cheque" in md and "100" in md


F = "https://www.au.bank.in/pdfs/au-forms/loan-agreements/"


def test_form_catalogue_fields():
    from ingest.pdf_types import form_category, form_title, language_of
    u = F + "E-Signed-Balance-Transfer-Agreement-Case-Bengali.pdf"
    assert form_title(u) == "E signed balance transfer agreement case"
    assert language_of(u) == "Bengali" and form_category(u) == "Loan agreements"
    assert language_of(F + "LAP-Agreement.pdf") == "English"
    assert language_of("https://www.au.bank.in/notice-board-language/x/Kannada_B.pdf") == "Kannada"


def test_form_languages_grouped_into_one_entry():
    from ingest.pdf_types import group_variants
    g = group_variants([F + "LAP-Agreement.pdf", F + "LAP-Agreement-tamil.pdf", F + "LAP-Agreement-Hindi.pdf",
                        F + "Sanction-Letter-Mudra-Tamil.pdf"])
    assert set(g) == {("Loan agreements", "Lap agreement"), ("Loan agreements", "Sanction letter mudra")}
    assert set(g[("Loan agreements", "Lap agreement")]) == {"English", "Tamil", "Hindi"}


S = "https://www.au.bank.in/content-fragmnets/pdf/service-fees/"


def test_dec15_rules_from_skipped_check():
    assert pdf_type(S + "current-account/Paryatan_Current_Account_V4.pdf") == "charges"
    assert pdf_type(S + "fincare/savings-account/Family-Savings-Program.pdf") == "charges"
    assert pdf_type(S + "current-account/old/PARYATAN_old.pdf") == "old version"
    assert pdf_type("https://www.au.bank.in/x/VIKRAY_old.pdf") == "old version"
    assert pdf_type("https://www.au.bank.in/test/concierge-Services.pdf") == "old version"
    assert pdf_type("https://www.au.bank.in/pdf/credit-card-member-agreement.pdf") == "terms & conditions"
    assert decide(S + "current-account/old/VIKRAY_old.pdf", {})["scope"] == "exclude"


P = "https://www.au.bank.in/pdf/"


@pytest.mark.parametrize("url,linked_from,scope,ptype", [
    # brochures / guides: kept only when a customer page links them
    (P + "ivy/priority-pass-guide.pdf", {"include"}, "include", "other"),
    (P + "Heart-to-Cart.pdf", {"low"}, "exclude", "other (not on a customer page)"),
    (P + "apy_brochure1.pdf", {"include", "low"}, "include", "product brochure"),
    # core documents: kept wherever they are linked
    (P + "Schedule-of-Charges.pdf", {"low"}, "include", "charges"),
    # skip types: skipped even on a customer page
    ("https://www.au.bank.in/pdf/au-select/AU Select (Mutual Funds) MARCH'25.pdf", {"include"}, "exclude", "monthly list"),
    ("https://www.au.bank.in/pdfs/other-reports/mgt-7---mgt-9/MGT-7_24-25.pdf", {"include"}, "exclude",
     "investor / disclosures"),
    ("https://www.au.bank.in/assets/csr-pdf/AU-Udyogini.pdf", {"include"}, "exclude", "corporate policy"),
    ("https://www.au.bank.in/au-insights/au-insights.pdf", {"include"}, "exclude", "market commentary"),
    (P + "brand-identity/Brand-Guidelines.pdf", {"include"}, "exclude", "corporate policy"),
    # gone from every page
    (P + "Schedule-of-Charges.pdf", set(), "exclude", "not linked any more"),
    # forms: catalogue
    (P + "tax-collected/tcs-undertaking.pdf", {"include"}, "catalogue", "forms"),
])
def test_decide_uses_where_it_is_linked(url, linked_from, scope, ptype):
    d = decide(url, linked_from)
    assert (d["scope"], d["pdf_type"]) == (scope, ptype)


def test_co_branded_card_is_not_brand_guidelines():
    assert pdf_type(P + "co-branded-credit-card-benefits.pdf") == "product brochure"


def test_au_pdf_links_on_redirect_target():
    from ingest.pdfs import au_pdf_links
    html = ('<a href="https://www.au.bank.in/pdfs/forex-card-rate-margin-schedule.pdf">x</a>'
            '<a href="/docs/a.PDF#page=2">y</a><a href="https://www.fedai.org.in/x.pdf">z</a>')
    assert au_pdf_links("https://sr.au.bank.in/forex-rates-card", html) == {
        "https://www.au.bank.in/pdfs/forex-card-rate-margin-schedule.pdf", "https://sr.au.bank.in/docs/a.PDF"}


@pytest.mark.parametrize("url,ptype", [
    ("https://uidai.gov.in/images/commdoc/List_of_Supporting_Document_for_Aadhaar_Enrolment_and_Update.pdf", "other website"),
    ("https://ncfe.org.in/images/pdfs/reports/NSFE_20-25_ENG.pdf", "other website"),
    ("https://www.au.bank.in/exclusive-offerings/Interview1.pdf", "media coverage"),
    ("https://www.au.bank.in/exclusive-offerings/Bloomberg-India-Finance-Rich-List_-Billionaires.pdf", "media coverage"),
    (P + "contact-us/point-of-contacts-for-law-enforcement-and-intelligence-agencie.pdf", "corporate policy"),
    ("https://www.au.bank.in/pdfs/trade-request-letter-formats/inwards/disposal-instruction-for-handling.pdf", "forms"),
    ("https://assets.au.bank.in/website/Heart+to+Cart+Booklet.pdf", "other"),          # AU's own asset host is fine
])
def test_dec15_review_of_kept_pdfs(url, ptype):
    assert pdf_type(url) == ptype


def test_one_slash_links_are_repaired():
    from ingest.pdf_types import repair_url
    bad = "https://www.au.bank.in/premium-banking/https:/www.aubank.in/pdf/SOC_CC-MITC(with-Schedule-of-Charges).pdf"
    assert repair_url(bad) == "https://www.aubank.in/pdf/SOC_CC-MITC(with-Schedule-of-Charges).pdf"
    assert pdf_type(bad) == "key facts / MITC"                        # AU's old domain counts as AU
    assert safe_url(bad).startswith("https://www.aubank.in/pdf/")
    assert pdf_type("https://www.au.bank.in/x/https:/www.visa.co.in/in-participating-airport-lounges.pdf") == "other website"


@pytest.mark.parametrize("name,ptype", [
    ("consolidated-soc-telugu.pdf", "other language copy"),
    ("Schedule-of-Charges-Hindi.pdf", "other language copy"),
    ("fastag-fastag-term_hindi-and-english.pdf", "other"),          # not a language copy (kept via its page)
    ("Schedule-of-Charges.pdf", "charges"),
])
def test_other_language_copies(name, ptype):
    assert pdf_type(P + name) == ptype


def test_carriage_returns_removed():
    assert "\r" not in to_markdown("T", ["SERVICE FEE RECKONER\r\nA must read\r"])


C = "https://www.au.bank.in/pdf/credit-card/"


def test_language_copies_read_once_or_listed():
    from ingest.pdf_types import language_copies_to_skip
    urls = [P + "Grievance-Redressal-Policy.pdf", P + "Grievance-Redressal-Policy-Hindi.pdf",     # English twin
            P + "Citizen-Charter-Tamil.pdf",                                                     # only one language
            C + "credit-card-mitc-tamil.pdf", C + "Credit-Card-MITC-Hindi.pdf", C + "credit-card-mitc-odia.pdf",
            P + "Fair-Practice-Code-Hindi.pdf", P + "Code-Fair-Practice.pdf"]                    # twin, other word order
    skip = language_copies_to_skip(urls)
    assert skip == {P + "Grievance-Redressal-Policy-Hindi.pdf", P + "Fair-Practice-Code-Hindi.pdf"}
    for u in (C + "Credit-Card-MITC-Hindi.pdf", C + "credit-card-mitc-odia.pdf", P + "Citizen-Charter-Tamil.pdf"):
        d = decide(u, {"include"}, skip)
        assert (d["scope"], d["pdf_type"]) == ("catalogue", "language-only document")     # listed, never read
    assert decide(P + "Grievance-Redressal-Policy-Hindi.pdf", {"include"}, skip)["scope"] == "exclude"


def test_language_rule_beats_content_folders():
    t = "https://www.au.bank.in/pdf/terms-and-conditions/mitc-tamil.pdf"
    s = "https://www.au.bank.in/content-fragmnets/pdf/service-fees/savings-account/Consolidated-SOC-Punjabi.pdf"
    assert pdf_type(t) == pdf_type(s) == "other language copy"
    assert pdf_type("https://www.au.bank.in/pdfs/au-forms/x/LAP-Agreement-tamil.pdf") == "forms"      # forms keep all
    assert pdf_type("https://www.au.bank.in/content-fragmnets/pdf/service-fees/old/x-hindi.pdf") == "old version"


def test_nul_bytes_removed():
    assert "\x00" not in to_markdown("T", ["Service\x00 fee"])


@pytest.mark.parametrize("url,ptype,scope", [
    ("https://www.au.bank.in/notice-board-language/secured-assets-possessed-under-the-sarfaesi-act/English.pdf",
     "legal notice (personal data)", "exclude"),
    ("https://www.au.bank.in/notice-board-language/master-direction-responsible-business-conduct/English.pdf",
     "regulator document", "exclude"),
    ("https://www.au.bank.in/notice-board-language/rtgs-neft-timings/English.pdf", "customer notice", "include"),
])
def test_notices_with_personal_data_or_regulator_text_skipped(url, ptype, scope):
    assert pdf_type(url) == ptype and decide(url)["scope"] == scope


def test_pages_that_repeat_the_whole_document_are_dropped():
    from ingest.pdf_text import dedupe_markdown_pages, drop_repeated_pages
    doc = "\n".join(f"Clause {i}: the cardholder shall pay dues on time." for i in range(40))
    pages = [doc, doc, doc + "\nextra line", "Schedule of charges\n" + "\n".join(f"Fee {i}: Rs {i}00" for i in range(12))]
    assert [bool(p) for p in drop_repeated_pages(pages)] == [True, False, False, True]
    normal = ["Header\nFooter\n" + "\n".join(f"Page {n} line {i}" for i in range(20)) for n in range(3)]
    assert all(drop_repeated_pages(normal))                       # shared header/footer only: all pages kept
    md = to_markdown("T", drop_repeated_pages(pages))
    assert md.count("## Page") == 2 and "## Page 4" in md
    stored = "# T\n\n## Page 1\n\n" + doc + "\n\n## Page 2\n\n" + doc
    assert dedupe_markdown_pages(stored).count("## Page") == 1


A = "https://www.au.bank.in/pdfs/au-forms/account-opening-forms/"


@pytest.mark.parametrize("name,title,lang", [
    ("Term-deposit-form(English)-term_deposit_form(english)oct2025.pdf", "Term deposit form", "English"),
    ("Termdepositformodia-termdepositformodiajuly2025.pdf", "Termdepositform", "Odia"),   # grouped by form_key
    ("AOF-Individual-aofindividualshindijuly2025.pdf", "Aof individual", "Hindi"),
    ("Vehicle-Loan-Application-Form-vehicle-loan-application-form-kannada.pdf", "Vehicle loan application form", "Kannada"),
    ("Account-Closure-Form-accountclosureformenglish.pdf", "Account closure form", "English"),
    ("Customer-Service-Menu.pdf", "Customer service menu", "English"),
])
def test_glued_form_names(name, title, lang):
    from ingest.pdf_types import form_title, language_of
    assert (form_title(A + name), language_of(A + name)) == (title, lang)


def test_glued_language_copies_grouped():
    from ingest.pdf_types import group_variants
    g = group_variants([A + "Term-deposit-form(English)-term_deposit_form(english)oct2025.pdf",
                        A + "Termdepositformodia-termdepositformodiajuly2025.pdf",
                        A + "Termdepositformurdu-termdepositformurdujuly2025.pdf"])
    assert list(g) == [("Account opening forms", "Term deposit form")]
    assert set(g[("Account opening forms", "Term deposit form")]) == {"English", "Odia", "Urdu"}


def test_custodian_is_not_odia():
    from ingest.pdf_types import language_of
    assert language_of(A + "custodian-declaration.pdf") == "English"


def test_garbled_text_layer_goes_to_ocr():
    from ingest.pdf_text import garbled
    assert garbled("ఎయు స�దేశ సేవింగ�్ ఖాతా ఎయు పా� టినం") and not garbled("General terms and conditions of the bank.")


def test_other_spellings_of_languages():
    from ingest.pdf_types import language_of
    assert language_of("https://www.au.bank.in/pdf/credit-card/MITC_SOC_CC_panjabi.pdf") == "Punjabi"
    assert pdf_type("https://www.au.bank.in/pdf/credit-card/MITC_SOC_CC_panjabi.pdf") == "other language copy"