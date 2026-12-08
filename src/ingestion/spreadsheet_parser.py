"""Convert CSV and Excel sheets into cited, searchable row groups."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.schemas import ParsedUnit


def parse_spreadsheet(
    path: Path,
    document_id: str,
    source_url: str | None = None,
    rows_per_unit: int = 40,
) -> list[ParsedUnit]:
    """Create one record per sheet-row range.

    A spreadsheet citation needs both its sheet and rows; keeping that metadata
    now is much better than trying to reconstruct it after embedding.
    """
    if path.suffix.lower() == ".csv":
        sheets = {"CSV": pd.read_csv(path)}
    else:
        sheets = pd.read_excel(path, sheet_name=None)

    units: list[ParsedUnit] = []
    for sheet_name, dataframe in sheets.items():
        dataframe = dataframe.fillna("")
        for start in range(0, len(dataframe), rows_per_unit):
            group = dataframe.iloc[start : start + rows_per_unit]
            csv_text = group.to_csv(index=False)
            units.append(
                ParsedUnit(
                    document_id=document_id,
                    source_file=str(path),
                    source_url=source_url,
                    page_start=None,
                    page_end=None,
                    section_title=f"Sheet: {sheet_name}",
                    content_type="spreadsheet_rows",
                    text=csv_text,
                    extraction_method="spreadsheet",
                    sheet_name=str(sheet_name),
                    row_start=start + 2,
                    row_end=start + len(group) + 1,
                )
            )
    return units
