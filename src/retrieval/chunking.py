"""Turn parsed records into citation-ready chunks.

This module intentionally chunks after parsing.  That order means every chunk
inherits page, section, sheet and source metadata from the original document.
"""

from __future__ import annotations

import json
from pathlib import Path

from src.schemas import Chunk


def _paragraphs(text: str) -> list[str]:
    paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
    return paragraphs or [text.strip()]


def _split_long_text(text: str, max_words: int) -> list[str]:
    words = text.split()
    return [" ".join(words[index : index + max_words]) for index in range(0, len(words), max_words)]


def chunk_unit(unit: dict, max_words: int = 220) -> list[Chunk]:
    """Chunk one parsed record without crossing its original citation boundary."""
    if max_words < 1:
        raise ValueError("max_words must be at least 1.")
    text = unit["text"].strip()
    if not text or text.startswith("[No text extracted"):
        return []

    chunks: list[Chunk] = []
    current_parts: list[str] = []
    current_size = 0
    index = 1

    for paragraph in _paragraphs(text):
        pieces = _split_long_text(paragraph, max_words)
        for piece in pieces:
            piece_size = len(piece.split())
            if current_parts and current_size + piece_size > max_words:
                chunks.append(_make_chunk(unit, index, "\n\n".join(current_parts)))
                index += 1
                current_parts, current_size = [], 0
            current_parts.append(piece)
            current_size += piece_size

    if current_parts:
        chunks.append(_make_chunk(unit, index, "\n\n".join(current_parts)))
    return chunks


def _make_chunk(unit: dict, index: int, text: str) -> Chunk:
    page_label = unit.get("page_start") or (
        f"{unit['sheet_name']}_{unit['row_start']}" if unit.get("sheet_name") and unit.get("row_start") else unit.get("sheet_name")
    ) or "content"
    return Chunk(
        chunk_id=f"{unit['document_id']}_{page_label}_{index:03d}",
        document_id=unit["document_id"],
        source_file=unit["source_file"],
        source_url=unit.get("source_url"),
        page_start=unit.get("page_start"),
        page_end=unit.get("page_end"),
        section_title=unit.get("section_title"),
        content_type=unit["content_type"],
        text=text,
        extraction_method=unit.get("extraction_method", "unknown"),
        sheet_name=unit.get("sheet_name"),
        row_start=unit.get("row_start"),
        row_end=unit.get("row_end"),
    )


def chunk_parsed_directory(parsed_dir: Path, output_path: Path, max_words: int = 220) -> list[Chunk]:
    """Read all parsed JSONL documents and write all chunks into one JSONL file."""
    chunks: list[Chunk] = []
    for path in sorted(parsed_dir.glob("*.jsonl")):
        with path.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    chunks.extend(chunk_unit(json.loads(line), max_words=max_words))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(json.dumps(chunk.to_dict(), ensure_ascii=False) + "\n")
    return chunks


def read_chunks(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]
