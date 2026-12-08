"""Local, privacy-conscious request logging for debugging the system."""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4


def new_request_id() -> str:
    return uuid4().hex


def log_query(
    log_path: Path,
    request_id: str,
    question: str,
    answer: dict,
    elapsed_ms: float,
    error: str | None = None,
) -> None:
    """Append a JSONL audit record without storing model prompts or secrets.

    The project demo logs user questions locally. A real enterprise deployment
    would apply retention policies, access controls and redaction rules first.
    """
    log_path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "request_id": request_id,
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "question": question,
        "route": answer.get("route"),
        "retrieved_chunk_ids": answer.get("debug", {}).get("retrieved_chunk_ids", []),
        "generated_sql": answer.get("debug", {}).get("sql"),
        "citation_count": len(answer.get("citations", [])),
        "elapsed_ms": round(elapsed_ms, 2),
        "error": error,
    }
    with log_path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


class RequestTimer:
    def __enter__(self):
        self.started = time.perf_counter()
        return self

    def __exit__(self, *_):
        self.elapsed_ms = (time.perf_counter() - self.started) * 1000
