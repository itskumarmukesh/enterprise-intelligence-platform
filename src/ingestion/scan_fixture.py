"""Create an image-only PDF fixture to test OCR fallback reproducibly."""

from __future__ import annotations

from pathlib import Path


def create_scanned_fixture(source_pdf: Path, output_pdf: Path, page_numbers: list[int]) -> None:
    """Rasterize selected one-based pages, then save them as an image-only PDF.

    The fixture is derived from a source page only for parser testing. It must be
    labelled as a test fixture, never presented as an original company document.
    """
    try:
        import fitz
    except ImportError as error:
        raise RuntimeError("Creating an OCR fixture requires PyMuPDF.") from error

    source = fitz.open(source_pdf)
    result = fitz.open()
    for page_number in page_numbers:
        if page_number < 1 or page_number > len(source):
            raise ValueError(f"Page {page_number} is outside the source PDF range 1-{len(source)}.")
        source_page = source[page_number - 1]
        pixmap = source_page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        image_bytes = pixmap.tobytes("png")
        page = result.new_page(width=source_page.rect.width, height=source_page.rect.height)
        page.insert_image(page.rect, stream=image_bytes)
    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    result.save(output_pdf)
    result.close()
    source.close()
