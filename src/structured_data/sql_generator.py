"""Safe SQL validation and a small transparent baseline query generator."""

from __future__ import annotations

import re


ALLOWED_TABLES = {"company_metrics"}
ALLOWED_COLUMNS = {
    "metric_name",
    "xbrl_tag",
    "fiscal_year",
    "fiscal_period",
    "period_end",
    "value",
    "unit",
    "filed_date",
    "form",
    "accession_number",
    "source_url",
}
FORBIDDEN_SQL = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|DETACH|PRAGMA|VACUUM|REPLACE)\b", re.IGNORECASE)
METRIC_ALIASES = {
    "revenue": "revenue",
    "sales": "revenue",
    "net income": "net_income",
    "profit": "net_income",
    "operating income": "operating_income",
    "r&d": "research_and_development",
    "research and development": "research_and_development",
    "cash": "cash_and_equivalents",
    "assets": "total_assets",
    "operating cash flow": "operating_cash_flow",
}


def validate_sql(sql: str) -> str:
    """Allow a single SELECT from our curated table and reject risky statements."""
    normalized = " ".join(sql.strip().split())
    if not normalized.upper().startswith("SELECT"):
        raise ValueError("Only SELECT queries are allowed.")
    if ";" in normalized.rstrip(";"):
        raise ValueError("Only one SQL statement is allowed.")
    if FORBIDDEN_SQL.search(normalized):
        raise ValueError("The query contains a forbidden SQL operation.")
    tables = {match.lower() for match in re.findall(r"\b(?:FROM|JOIN)\s+([a-zA-Z_][\w]*)", normalized, flags=re.IGNORECASE)}
    if not tables or not tables.issubset(ALLOWED_TABLES):
        raise ValueError("The query may read only the approved company_metrics table.")
    return normalized.rstrip(";") + " LIMIT 1000" if " LIMIT " not in normalized.upper() else normalized.rstrip(";")


def generate_baseline_sql(question: str) -> str | None:
    """Create simple, inspectable trend SQL without an LLM.

    This baseline teaches the schema first.  Later an LLM may propose SQL, but
    the same validator will still protect the database.
    """
    lowered = question.lower()
    # Check specific phrases before their shorter parts: otherwise "operating
    # cash flow" would match "cash" and query the wrong metric.
    metric = next(
        (canonical for phrase, canonical in sorted(METRIC_ALIASES.items(), key=lambda item: len(item[0]), reverse=True) if phrase in lowered),
        None,
    )
    if metric is None:
        return None
    year_match = re.search(r"\b(20\d{2})\b", lowered)
    if year_match:
        year = int(year_match.group(1))
        if "why" in lowered and "change" in lowered:
            return (
                "SELECT metric_name, fiscal_year, value, unit, period_end, source_url "
                "FROM company_metrics "
                f"WHERE metric_name = '{metric}' AND fiscal_year IN ({year - 1}, {year}) "
                "ORDER BY fiscal_year"
            )
        return (
            "SELECT metric_name, fiscal_year, value, unit, period_end, source_url "
            "FROM company_metrics "
            f"WHERE metric_name = '{metric}' AND fiscal_year = {year} "
            "ORDER BY fiscal_year"
        )
    count_match = re.search(r"\b(?:last|past|latest)\s+(\d+)\s+(?:fiscal\s+)?years?\b", lowered)
    word_counts = {"three": 3, "four": 4, "five": 5, "ten": 10}
    word_match = re.search(r"\b(?:last|past|latest)\s+(three|four|five|ten)\s+(?:fiscal\s+)?years?\b", lowered)
    count = int(count_match.group(1)) if count_match else word_counts[word_match.group(1)] if word_match else None
    if count is not None and not 1 <= count <= 20:
        return None
    order = "DESC" if count else "ASC"
    limit = f" LIMIT {count}" if count else ""
    return (
        "SELECT metric_name, fiscal_year, value, unit, period_end, source_url "
        "FROM company_metrics "
        f"WHERE metric_name = '{metric}' "
        f"ORDER BY fiscal_year {order}{limit}"
    )
