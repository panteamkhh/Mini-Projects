"""Unit tests for InsightReportGenerator (Day 18 - Insight Report Generator)."""

import pytest

from generate_data import generate_dataset
from main import InsightReportGenerator, Insight


@pytest.fixture
def generator(tmp_path):
    csv_path = tmp_path / "quarterly_sales.csv"
    generate_dataset(n_rows=400, seed=4).to_csv(csv_path, index=False)
    return InsightReportGenerator(csv_path=csv_path)


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        InsightReportGenerator(csv_path=tmp_path / "nope.csv")


def test_compute_kpis_has_expected_keys(generator):
    kpis = generator.compute_kpis()
    assert set(kpis.keys()) == {"Total Revenue", "Total Orders", "Avg Order Value", "Top Region"}


def test_compute_kpis_total_orders_matches_row_count(generator):
    kpis = generator.compute_kpis()
    assert kpis["Total Orders"] == f"{len(generator.df):,}"


def test_generate_insights_returns_insight_objects(generator):
    insights = generator.generate_insights()
    assert len(insights) >= 3
    assert all(isinstance(i, Insight) for i in insights)
    assert all(len(i.text) > 0 for i in insights)


def test_detect_anomalies_finds_injected_spike(generator):
    """The real quarterly_sales.csv (default path) has a known injected
    Electronics anomaly in June; verify detection works against it directly."""
    real_generator = InsightReportGenerator(csv_path="data/quarterly_sales.csv")
    anomalies = real_generator.detect_anomalies(z_threshold=2.0)
    assert len(anomalies) >= 1
    assert any("Electronics" in a.text and "2024-06" in a.text for a in anomalies)


def test_detect_anomalies_returns_empty_list_for_flat_data(tmp_path):
    import pandas as pd
    flat_csv = tmp_path / "flat.csv"
    pd.DataFrame({
        "order_id": [f"ORD-{i}" for i in range(20)],
        "order_date": pd.date_range("2024-01-01", periods=20, freq="15D"),
        "region": ["North"] * 20,
        "product_category": ["Electronics"] * 20,
        "customer_segment": ["Consumer"] * 20,
        "quantity": [2] * 20,
        "revenue": [100.0] * 20,  # perfectly flat, no variance
    }).to_csv(flat_csv, index=False)

    flat_generator = InsightReportGenerator(csv_path=flat_csv)
    assert flat_generator.detect_anomalies() == []


def test_render_html_creates_file(generator, tmp_path):
    output_path = tmp_path / "report.html"
    saved_path = generator.render_html(output_path=output_path)

    assert saved_path == output_path
    assert output_path.exists()


def test_render_html_contains_key_sections(generator, tmp_path):
    output_path = tmp_path / "report.html"
    generator.render_html(output_path=output_path)

    html = output_path.read_text(encoding="utf-8")
    assert "Key Metrics" in html
    assert "Revenue Trend" in html
    assert "Key Insights" in html
    assert "base64" in html  # charts are embedded, not linked


def test_render_html_creates_output_dir_if_missing(generator, tmp_path):
    output_path = tmp_path / "nested" / "report.html"
    assert not output_path.parent.exists()

    generator.render_html(output_path=output_path)
    assert output_path.exists()
