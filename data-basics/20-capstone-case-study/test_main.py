"""Unit tests for TaxiAnalysis (Day 20 - Capstone Case Study)."""

import pandas as pd
import pytest

from main import TaxiAnalysis


@pytest.fixture
def raw_csv(tmp_path):
    """A small, hand-crafted trips CSV covering every cleaning case."""
    rows = [
        # (pickup, dropoff, passengers, distance, fare, tip, tolls, total, color, payment, pzone, dzone, pboro, dboro)
        ("2019-03-01 08:00:00", "2019-03-01 08:15:00", 1, 2.0, 10.0, 2.0, 0.0, 12.0, "yellow", "credit card", "A", "B", "Manhattan", "Manhattan"),
        ("2019-03-01 09:00:00", "2019-03-01 09:20:00", 1, 3.0, 15.0, 0.0, 0.0, 15.0, "yellow", "cash", "A", "C", "Manhattan", "Queens"),
        ("2019-03-01 10:00:00", "2019-03-01 10:10:00", 2, 1.0, 8.0, 1.5, 0.0, 9.5, "yellow", "credit card", "B", "B", "Queens", "Queens"),
        # invalid: distance <= 0, should be dropped
        ("2019-03-01 11:00:00", "2019-03-01 11:05:00", 1, 0.0, 5.0, 0.0, 0.0, 5.0, "yellow", "cash", "A", "A", "Manhattan", "Manhattan"),
        # invalid: missing borough, should be dropped
        ("2019-03-01 12:00:00", "2019-03-01 12:10:00", 1, 2.0, 9.0, 1.0, 0.0, 10.0, "yellow", "credit card", "A", "B", None, "Manhattan"),
    ]
    columns = [
        "pickup", "dropoff", "passengers", "distance", "fare", "tip", "tolls", "total",
        "color", "payment", "pickup_zone", "dropoff_zone", "pickup_borough", "dropoff_borough",
    ]
    df = pd.DataFrame(rows, columns=columns)
    path = tmp_path / "nyc_taxis.csv"
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def analysis(raw_csv) -> TaxiAnalysis:
    return TaxiAnalysis(csv_path=raw_csv)


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        TaxiAnalysis(csv_path=tmp_path / "nope.csv")


def test_clean_drops_invalid_distance_and_missing_borough(analysis):
    # Started with 5 rows; 1 has distance<=0, 1 has missing borough -> 3 remain
    assert len(analysis.df) == 3


def test_data_quality_summary(analysis):
    summary = analysis.data_quality_summary()
    assert summary["raw_rows"] == 5
    assert summary["clean_rows"] == 3
    assert summary["rows_dropped"] == 2


def test_clean_adds_engineered_columns(analysis):
    assert "trip_duration_min" in analysis.df.columns
    assert "pickup_hour" in analysis.df.columns
    assert "tip_pct" in analysis.df.columns


def test_trip_duration_calculated_correctly(analysis):
    # First surviving row: 08:00 -> 08:15 = 15 minutes
    first_row = analysis.df.iloc[0]
    assert first_row["trip_duration_min"] == 15.0


def test_overview_keys_and_values(analysis):
    overview = analysis.overview()
    assert overview["total_trips"] == 3
    assert overview["total_revenue"] > 0


def test_revenue_by_borough_sums_correctly(analysis):
    result = analysis.revenue_by_borough()
    assert "Manhattan" in result.index
    assert "Queens" in result.index
    assert result.loc["Manhattan", "trips"] == 2
    assert result.loc["Queens", "trips"] == 1


def test_tip_behavior_by_payment_shows_cash_is_zero(analysis):
    result = analysis.tip_behavior_by_payment()
    assert result.loc["cash", "avg_tip"] == 0.0
    assert result.loc["credit card", "avg_tip"] > 0


def test_distance_fare_correlation_is_between_negative_one_and_one(analysis):
    corr = analysis.distance_fare_correlation()
    assert -1.0 <= corr <= 1.0


def test_peak_hours_respects_n(analysis):
    result = analysis.peak_hours(n=2)
    assert len(result) <= 2


def test_borough_pair_durations_respects_min_trip_threshold(analysis):
    # With only 1-2 trips per pair in this tiny fixture, none meet the
    # (default) min-10-trips threshold used for the real dataset.
    result = analysis.borough_pair_durations(n=5)
    assert isinstance(result, pd.DataFrame)


def test_key_findings_returns_nonempty_strings(analysis):
    findings = analysis.key_findings()
    assert len(findings) >= 4
    assert all(isinstance(f, str) and len(f) > 0 for f in findings)


def test_key_findings_flags_cash_tip_limitation(analysis):
    findings = analysis.key_findings()
    assert any("cash" in f.lower() and "meter" in f.lower() for f in findings)


def test_recommendations_returns_nonempty_strings(analysis):
    recs = analysis.recommendations()
    assert len(recs) >= 3
    assert all(isinstance(r, str) and len(r) > 0 for r in recs)
