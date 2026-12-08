from src.retrieval.chunking import chunk_unit


def test_chunk_preserves_citation_metadata():
    unit = {
        "document_id": "annual_report",
        "source_file": "annual.pdf",
        "source_url": "https://example.com/report",
        "page_start": 12,
        "page_end": 12,
        "section_title": "Risk Factors",
        "content_type": "page_text",
        "text": "A useful paragraph about cloud risk and competition.",
        "extraction_method": "native_text",
    }
    chunk = chunk_unit(unit)[0]
    assert chunk.document_id == "annual_report"
    assert chunk.page_start == 12
    assert chunk.section_title == "Risk Factors"


def test_spreadsheet_row_groups_have_distinct_chunk_ids():
    base = {
        "document_id": "table",
        "source_file": "table.csv",
        "source_url": "https://example.com/table.csv",
        "page_start": None,
        "page_end": None,
        "section_title": "Sheet: CSV",
        "content_type": "spreadsheet_rows",
        "text": "fiscal_year,revenue\n2024,100",
        "extraction_method": "spreadsheet",
        "sheet_name": "CSV",
        "row_end": 41,
    }
    first = chunk_unit({**base, "row_start": 2})[0]
    second = chunk_unit({**base, "row_start": 42})[0]
    assert first.chunk_id != second.chunk_id
