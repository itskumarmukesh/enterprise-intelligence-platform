"""Validate that an LLM refers only to the evidence supplied in its prompt."""

from __future__ import annotations

import re


SOURCE_MARKER = re.compile(r"\[Source\s+(\d+)\]")


def has_valid_source_markers(text: str, evidence_count: int) -> bool:
    """Require at least one valid prompt citation and reject invented source numbers."""
    markers = [int(value) for value in SOURCE_MARKER.findall(text)]
    return bool(markers) and all(1 <= marker <= evidence_count for marker in markers)
