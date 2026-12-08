"""Turn the wide SEC company-facts response into a narrow analytics table."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date


# These tags are a transparent, starting data contract.  A production system
# would maintain mappings per company and validate each reported concept.
METRIC_DEFINITIONS = {
    "revenue": ("RevenueFromContractWithCustomerExcludingAssessedTax", "USD"),
    "net_income": ("NetIncomeLoss", "USD"),
    "operating_income": ("OperatingIncomeLoss", "USD"),
    "research_and_development": ("ResearchAndDevelopmentExpense", "USD"),
    "cash_and_equivalents": ("CashAndCashEquivalentsAtCarryingValue", "USD"),
    "total_assets": ("Assets", "USD"),
    "operating_cash_flow": ("NetCashProvidedByUsedInOperatingActivities", "USD"),
}


def curate_annual_metrics(payload: dict, cik: str) -> list[dict]:
    """Select one full-year or year-end 10-K observation per Microsoft fiscal year.

    SEC data can contain amended filings and several contexts for the same year.
    ``fy`` and ``fp`` describe the filing, which also contains comparative facts.
    The fact's end date identifies its actual year. Microsoft closes in June;
    a duration metric must cover approximately a full year.
    """
    us_gaap = payload.get("facts", {}).get("us-gaap", {})
    rows: list[dict] = []

    for metric_name, (tag, unit) in METRIC_DEFINITIONS.items():
        concept = us_gaap.get(tag)
        if not concept:
            continue
        facts = concept.get("units", {}).get(unit, [])
        is_instant = metric_name in {"cash_and_equivalents", "total_assets"}
        annual = [fact for fact in facts if _is_annual_microsoft_fact(fact, is_instant)]
        for fact in _latest_per_fiscal_year(annual):
            accession = fact.get("accn", "")
            rows.append(
                {
                    "metric_name": metric_name,
                    "xbrl_tag": tag,
                    "fiscal_year": date.fromisoformat(fact["end"]).year,
                    "fiscal_period": fact.get("fp", "FY"),
                    "period_end": fact.get("end"),
                    "value": float(fact["val"]),
                    "unit": unit,
                    "filed_date": fact.get("filed"),
                    "form": fact.get("form"),
                    "accession_number": accession,
                    "source_url": f"https://data.sec.gov/api/xbrl/companyfacts/CIK{str(cik).zfill(10)}.json",
                }
            )
    return sorted(rows, key=lambda row: (row["metric_name"], row["fiscal_year"]))


def _latest_per_fiscal_year(facts: Iterable[dict]) -> list[dict]:
    latest: dict[int, dict] = {}
    for fact in facts:
        year = date.fromisoformat(fact["end"]).year
        previous = latest.get(year)
        if previous is None or (str(fact.get("filed", "")), str(fact.get("accn", ""))) > (
            str(previous.get("filed", "")), str(previous.get("accn", ""))
        ):
            latest[year] = fact
    return list(latest.values())


def _is_annual_microsoft_fact(fact: dict, is_instant: bool) -> bool:
    if fact.get("form") != "10-K" or fact.get("fp") != "FY" or fact.get("val") is None:
        return False
    try:
        end = date.fromisoformat(fact["end"])
        if end.month != 6:  # Microsoft fiscal year ends in June.
            return False
        if is_instant:
            return not fact.get("start")
        start = date.fromisoformat(fact["start"])
        return 330 <= (end - start).days <= 400
    except (KeyError, TypeError, ValueError):
        return False
