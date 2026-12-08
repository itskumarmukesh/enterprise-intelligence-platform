"""Convert trusted SQL rows into a serialisable chart specification."""

from __future__ import annotations


def make_metric_chart(rows: list[dict], title: str) -> dict | None:
    """Return a small Plotly-compatible line chart only for time-series results."""
    if not rows or not {"fiscal_year", "value"}.issubset(rows[0]):
        return None
    unit = rows[0].get("unit", "")
    return {
        "data": [
            {
                "type": "scatter",
                "mode": "lines+markers",
                "x": [row["fiscal_year"] for row in rows],
                "y": [row["value"] for row in rows],
                "name": rows[0].get("metric_name", "metric"),
            }
        ],
        "layout": {"title": title, "xaxis": {"title": "Fiscal year"}, "yaxis": {"title": unit}},
    }
