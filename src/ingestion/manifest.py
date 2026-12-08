"""Create a source manifest before parsing files.

A manifest is a small inventory: it proves which source file was used and lets
us notice if a document is silently replaced later.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path


SUPPORTED_EXTENSIONS = {".pdf", ".csv", ".xlsx", ".xls"}


def sha256_file(path: Path, block_size: int = 1024 * 1024) -> str:
    """Return a stable fingerprint for a file without loading it all at once."""
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while block := file.read(block_size):
            digest.update(block)
    return digest.hexdigest()


def make_document_id(path: Path) -> str:
    """Turn a filename into an ID that is safe to use in chunk IDs and databases."""
    normalized = "".join(character.lower() if character.isalnum() else "_" for character in path.stem)
    return "_".join(part for part in normalized.split("_") if part)


def build_manifest(raw_dir: Path, source_urls: dict[str, str] | None = None) -> list[dict]:
    """Inventory every supported raw file under ``raw_dir``.

    ``source_urls`` maps a document ID to its official download page.  The URL is
    optional in code because local test fixtures will not have a public URL.
    """
    source_urls = source_urls or {}
    entries: list[dict] = []

    for path in sorted(raw_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        document_id = make_document_id(path)
        entries.append(
            {
                "document_id": document_id,
                "relative_path": str(path.relative_to(raw_dir.parent.parent)),
                "file_name": path.name,
                "file_type": path.suffix.lower().removeprefix("."),
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
                "source_url": source_urls.get(document_id),
                "recorded_at_utc": datetime.now(UTC).isoformat(),
            }
        )
    return entries


def write_manifest(entries: list[dict], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(entries, indent=2), encoding="utf-8")
