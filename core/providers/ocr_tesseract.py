"""OCR with Tesseract (local, free). In the finals: Amazon Textract (better with tables) behind the same interface."""

import subprocess


class TesseractOCR:
    def __init__(self, cmd: str = "tesseract", dpi: int = 300, lang: str = "eng", runner=subprocess.run):
        self.cmd, self.dpi, self.lang, self._run = cmd, dpi, lang, runner

    def image_to_text(self, png: bytes) -> str:
        # psm 6 = treat the page as one block of text: keeps fee-table rows on one line;
        # preserve_interword_spaces keeps column gaps, so cells stay apart
        r = self._run([self.cmd, "stdin", "stdout", "-l", self.lang, "--psm", "6", "-c", "preserve_interword_spaces=1"],
                      input=png, capture_output=True, timeout=180)
        if r.returncode != 0:
            raise RuntimeError(f"tesseract failed: {r.stderr.decode('utf-8', 'replace')[:200]}")
        return r.stdout.decode("utf-8", "replace")

    def pdf_to_text(self, pdf: bytes) -> list[str]:
        """One string per page."""
        import io

        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(pdf)
        pages = []
        try:
            for i in range(len(doc)):
                img = doc[i].render(scale=self.dpi / 72).to_pil().convert("L")      # greyscale helps OCR
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                pages.append(self.image_to_text(buf.getvalue()))
        finally:
            doc.close()
        return pages