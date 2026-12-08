import pytest

from src.structured_data.sql_generator import generate_baseline_sql, validate_sql


def test_valid_select_is_allowed():
    sql = validate_sql("SELECT fiscal_year, value FROM company_metrics")
    assert sql.startswith("SELECT")
    assert "LIMIT 1000" in sql


@pytest.mark.parametrize("sql", ["DELETE FROM company_metrics", "SELECT * FROM sqlite_master", "SELECT * FROM company_metrics; DROP TABLE company_metrics"])
def test_unsafe_sql_is_rejected(sql):
    with pytest.raises(ValueError):
        validate_sql(sql)


def test_specific_cash_flow_phrase_does_not_fall_back_to_cash_balance():
    sql = generate_baseline_sql("Show operating cash flow for the last five years")
    assert "operating_cash_flow" in sql


def test_last_five_years_limits_to_five():
    sql = generate_baseline_sql("Show revenue for the last five fiscal years")
    assert "ORDER BY fiscal_year DESC LIMIT 5" in sql


def test_why_revenue_changed_fetches_both_years():
    sql = generate_baseline_sql("Why did revenue change in fiscal year 2025?")
    assert "fiscal_year IN (2024, 2025)" in sql
