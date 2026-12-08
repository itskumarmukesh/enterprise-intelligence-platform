"""Build displayable citations directly from retrieved metadata."""

from __future__ import annotations

from src.schemas import Citation


def citation_from_match(match: dict) -> Citation:
    metadata = match["metadata"]
    page_start = _as_optional_int(metadata.get("page_start"))
    page_end = _as_optional_int(metadata.get("page_end"))
    sheet_name = metadata.get("sheet_name") or None
    label = metadata["document_id"].replace("_", " ").title()
    if page_start:
        label += f", p. {page_start}" if page_start == page_end else f", pp. {page_start}-{page_end}"
    elif sheet_name:
        label += f", sheet: {sheet_name}"

    return Citation(
        document_id=metadata["document_id"],
        label=label,
        source_url=metadata.get("source_url") or None,
        page_start=page_start,
        page_end=page_end,
        chunk_id=match["chunk_id"],
    )


def _as_optional_int(value):
    if value in (None, "", 0, "0"):
        return None
    return int(value)
