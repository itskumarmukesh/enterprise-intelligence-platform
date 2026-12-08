"""Small shared data structures.

These records are the contract between project phases.  For example, a chunk
always retains its document, page and source URL so citations can be built
without guessing later.
"""

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ParsedUnit:
    document_id: str
    source_file: str
    source_url: str | None
    page_start: int | None
    page_end: int | None
    section_title: str | None
    content_type: str
    text: str
    extraction_method: str = "native_text"
    sheet_name: str | None = None
    row_start: int | None = None
    row_end: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Chunk:
    chunk_id: str
    document_id: str
    source_file: str
    source_url: str | None
    page_start: int | None
    page_end: int | None
    section_title: str | None
    content_type: str
    text: str
    extraction_method: str
    sheet_name: str | None = None
    row_start: int | None = None
    row_end: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Citation:
    document_id: str
    label: str
    source_url: str | None
    page_start: int | None = None
    page_end: int | None = None
    chunk_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Answer:
    text: str
    route: str
    citations: list[Citation] = field(default_factory=list)
    table: list[dict[str, Any]] | None = None
    chart: dict[str, Any] | None = None
    debug: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        return result
