"""Coordinate parsing and persist normalized JSONL records."""

from __future__ import annotations

import json
from pathlib import Path

from src.ingestion.manifest import make_document_id
from src.ingestion.pdf_parser import parse_pdf
from src.ingestion.spreadsheet_parser import parse_spreadsheet
from src.schemas import ParsedUnit


def parse_file(path: Path, source_url: str | None, enable_ocr: bool) -> list[ParsedUnit]:
    document_id = make_document_id(path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return parse_pdf(path, document_id, source_url, enable_ocr=enable_ocr)
    if suffix in {".csv", ".xlsx", ".xls"}:
        return parse_spreadsheet(path, document_id, source_url)
    raise ValueError(f"Unsupported source type: {path.name}")


def write_jsonl(units: list[ParsedUnit], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        for unit in units:
            file.write(json.dumps(unit.to_dict(), ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def ingest_directory(
    raw_dir: Path,
    output_dir: Path,
    source_urls: dict[str, str] | None = None,
    enable_ocr: bool = False,
) -> dict[str, int]:
    """Parse all supported files and write one JSONL file per source document."""
    source_urls = source_urls or {}
    counts: dict[str, int] = {}
    for path in sorted(raw_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in {".pdf", ".csv", ".xlsx", ".xls"}:
            continue
        document_id = make_document_id(path)
        units = parse_file(path, source_urls.get(document_id), enable_ocr)
        write_jsonl(units, output_dir / f"{document_id}.jsonl")
        counts[document_id] = len(units)
    return counts
