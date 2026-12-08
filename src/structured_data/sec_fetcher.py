"""Download public SEC company facts with an explicit user agent."""

from __future__ import annotations

import json
from pathlib import Path

import requests


SEC_COMPANY_FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"


def normalize_cik(cik: str) -> str:
    """SEC endpoints require a ten-digit CIK."""
    digits = "".join(character for character in cik if character.isdigit())
    if not digits:
        raise ValueError("CIK must contain digits.")
    return digits.zfill(10)


def fetch_company_facts(cik: str, user_agent: str, timeout_seconds: int = 30) -> dict:
    """Fetch facts once from SEC and return decoded JSON.

    The SEC asks automated clients to identify themselves.  Use a value such as
    ``Your Name your.email@example.com``; do not use a blank or fake identity.
    """
    if not user_agent or "@" not in user_agent:
        raise ValueError("Provide a descriptive SEC user agent containing a contact email address.")
    url = SEC_COMPANY_FACTS_URL.format(cik=normalize_cik(cik))
    response = requests.get(url, headers={"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"}, timeout=timeout_seconds)
    response.raise_for_status()
    return response.json()


def save_company_facts(payload: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
