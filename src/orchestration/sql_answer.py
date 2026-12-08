"""Build transparent answers from validated SQL results."""

from __future__ import annotations

from src.schemas import Answer, Citation
from src.structured_data.chart_generator import make_metric_chart


def make_sql_answer(question: str, sql: str, rows: list[dict], route: str = "sql") -> Answer:
    if not rows:
        return Answer(
            text="The approved financial database did not contain a matching value. Try naming a supported metric or fiscal year.",
            route=route,
            debug={"sql": sql},
        )

    rows = sorted(rows, key=lambda row: row["fiscal_year"])
    first = rows[0]
    metric = str(first.get("metric_name", "metric")).replace("_", " ")
    if len(rows) == 1:
        text = f"{metric.title()} for fiscal year {first['fiscal_year']} was {first['value']:,.0f} {first.get('unit', '')}."
    else:
        start, end = rows[0], rows[-1]
        text = (
            f"{metric.title()} is available from fiscal year {start['fiscal_year']} to {end['fiscal_year']}. "
            f"The returned values are shown in the table and chart."
        )

    citations = [
        Citation(
            document_id="sec_company_facts",
            label=f"SEC company facts: {metric} FY{row['fiscal_year']}",
            source_url=row.get("source_url"),
        )
        for row in rows
    ]
    return Answer(
        text=text,
        route=route,
        citations=citations,
        table=rows,
        chart=make_metric_chart(rows, title=metric.title()),
        debug={"sql": sql},
    )
