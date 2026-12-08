"""Small SQLite data mart used by the finance route."""

from __future__ import annotations

import sqlite3
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS company_metrics (
    metric_name TEXT NOT NULL,
    xbrl_tag TEXT NOT NULL,
    fiscal_year INTEGER NOT NULL,
    fiscal_period TEXT NOT NULL,
    period_end TEXT,
    value REAL NOT NULL,
    unit TEXT NOT NULL,
    filed_date TEXT,
    form TEXT,
    accession_number TEXT,
    source_url TEXT NOT NULL,
    PRIMARY KEY (metric_name, fiscal_year, fiscal_period, accession_number)
);
CREATE INDEX IF NOT EXISTS idx_company_metrics_metric_year
    ON company_metrics(metric_name, fiscal_year);
"""


def initialise_database(database_path: Path) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.executescript(SCHEMA)


def replace_company_metrics(database_path: Path, rows: list[dict]) -> None:
    """Replace curated data as one transaction so the table stays internally consistent."""
    initialise_database(database_path)
    columns = (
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
    )
    statement = f"INSERT INTO company_metrics ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})"
    with sqlite3.connect(database_path) as connection:
        connection.execute("DELETE FROM company_metrics")
        connection.executemany(statement, [tuple(row.get(column) for column in columns) for row in rows])


def execute_select(database_path: Path, sql: str) -> list[dict]:
    """Run an already validated read-only query and return JSON-friendly rows."""
    with sqlite3.connect(database_path.resolve().as_uri() + "?mode=ro", uri=True) as connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.execute(sql)
        return [dict(row) for row in cursor.fetchall()]
