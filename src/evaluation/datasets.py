"""Read hand-labeled evaluation questions from JSONL."""

from __future__ import annotations

import json
from pathlib import Path


REQUIRED_FIELDS = {"id", "question", "expected_route"}


def load_questions(path: Path) -> list[dict]:
    questions: list[dict] = []
    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            missing = REQUIRED_FIELDS.difference(row)
            if missing:
                raise ValueError(f"Question at line {line_number} is missing {sorted(missing)}")
            questions.append(row)
    return questions
