"""Parse digital PDFs and use OCR only when a page contains little native text."""

from __future__ import annotations

from pathlib import Path

from src.schemas import ParsedUnit


def _likely_heading(lines: list[str]) -> str | None:
    """Use a cautious heading heuristic; the original page remains the authority."""
    for line in lines[:8]:
        compact = line.strip()
        if 3 <= len(compact) <= 120 and (compact.isupper() or compact.istitle()):
            return compact
    return None


def _ocr_page(page) -> str:
    """Render one page then ask Tesseract to read the image.

    Imports live here so digital-only ingestion does not require OCR packages.
    """
    try:
        import fitz
        import pytesseract
        from PIL import Image
    except ImportError as error:
        raise RuntimeError(
            "OCR is enabled but pytesseract or Pillow is missing. Install the project requirements "
            "and the Tesseract desktop application."
        ) from error

    pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
    image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    return pytesseract.image_to_string(image)


def parse_pdf(
    path: Path,
    document_id: str,
    source_url: str | None = None,
    enable_ocr: bool = False,
    min_native_characters: int = 40,
) -> list[ParsedUnit]:
    """Return one normalized record per PDF page.

    Page-level records make page citations reliable.  Chunking happens later,
    after every record has source metadata.
    """
    try:
        import fitz
    except ImportError as error:
        raise RuntimeError("PDF parsing requires PyMuPDF. Run: pip install -r requirements.txt") from error

    document = fitz.open(path)
    units: list[ParsedUnit] = []
    for page_index, page in enumerate(document):
        native_text = page.get_text("text").strip()
        method = "native_text"
        text = native_text

        if enable_ocr and len(native_text) < min_native_characters:
            ocr_text = _ocr_page(page).strip()
            if ocr_text:
                text = ocr_text
                method = "ocr"

        if not text:
            text = "[No text extracted from this page.]"
            method = "unreadable"

        lines = [line for line in text.splitlines() if line.strip()]
        units.append(
            ParsedUnit(
                document_id=document_id,
                source_file=str(path),
                source_url=source_url,
                page_start=page_index + 1,
                page_end=page_index + 1,
                section_title=_likely_heading(lines),
                content_type="page_text",
                text=text,
                extraction_method=method,
            )
        )
    document.close()
    return units
