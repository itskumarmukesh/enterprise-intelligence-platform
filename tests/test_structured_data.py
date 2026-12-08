from src.structured_data.database import execute_select, replace_company_metrics
from src.structured_data.transform_facts import curate_annual_metrics


def test_curates_latest_annual_revenue_fact():
    payload = {
        "facts": {
            "us-gaap": {
                "RevenueFromContractWithCustomerExcludingAssessedTax": {
                    "units": {
                        "USD": [
                            {"form": "10-K", "fp": "FY", "fy": 2024, "val": 100, "filed": "2024-07-30", "start": "2023-07-01", "end": "2024-06-30", "accn": "old"},
                            {"form": "10-K", "fp": "FY", "fy": 2025, "val": 110, "filed": "2025-08-10", "start": "2023-07-01", "end": "2024-06-30", "accn": "new"},
                            {"form": "10-K", "fp": "FY", "fy": 2025, "val": 30, "filed": "2025-08-10", "start": "2025-04-01", "end": "2025-06-30", "accn": "quarter"},
                        ]
                    }
                }
            }
        }
    }
    rows = curate_annual_metrics(payload, "789019")
    assert len(rows) == 1
    assert rows[0]["value"] == 110
    assert rows[0]["accession_number"] == "new"
    assert rows[0]["fiscal_year"] == 2024


def test_metrics_can_be_written_and_read_from_sqlite(tmp_path):
    database_path = tmp_path / "metrics.db"
    rows = [
        {
            "metric_name": "revenue",
            "xbrl_tag": "RevenueFromContractWithCustomerExcludingAssessedTax",
            "fiscal_year": 2025,
            "fiscal_period": "FY",
            "period_end": "2025-06-30",
            "value": 281_724_000_000,
            "unit": "USD",
            "filed_date": "2025-07-30",
            "form": "10-K",
            "accession_number": "example",
            "source_url": "https://example.com",
        }
    ]
    replace_company_metrics(database_path, rows)
    result = execute_select(database_path, "SELECT metric_name, value FROM company_metrics")
    assert result == [{"metric_name": "revenue", "value": 281_724_000_000.0}]
