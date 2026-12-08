"""Write compact Markdown reports that are easy to include in a README."""

from __future__ import annotations

import json
from pathlib import Path


def write_evaluation_report(title: str, result: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"# {title}", "", f"Questions scored: {result.get('questions_scored', 0)}", ""]
    for key, value in result.items():
        if key in {"details", "questions_scored"}:
            continue
        lines.append(f"- {key}: {value:.3f}" if isinstance(value, float) else f"- {key}: {value}")
    lines.extend(["", "## Per-question results", "", "```json", json.dumps(result.get("details", []), indent=2), "```"])
    output_path.write_text("\n".join(lines), encoding="utf-8")
