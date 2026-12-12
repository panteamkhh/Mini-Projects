"""
Day 20 - Capstone Case Study: NYC Taxi Trips (March 2019)

An end-to-end case study on a real dataset — cleaning, EDA,
business questions, and data-backed recommendations — meant to be
the flagship piece of the portfolio. Every earlier skill (Days 11-19:
pandas, cleaning, EDA, visualization, SQL-style thinking, stats,
reporting) comes together here on messy, real, non-synthetic data.

Run directly for a full console case-study report:
    python main.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


class TaxiAnalysis:
    """End-to-end analysis of the NYC taxi trips dataset."""

    def __init__(self, csv_path: str | Path = "data/nyc_taxis.csv") -> None:
        self.csv_path = Path(csv_path)
        self.raw_df: pd.DataFrame = self._load_raw()
        self.df: pd.DataFrame = self.clean(self.raw_df)

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------
    def _load_raw(self) -> pd.DataFrame:
        if not self.csv_path.exists():
            raise FileNotFoundError(
                f"Dataset not found at {self.csv_path}. "
                "Run `python fetch_data.py` first."
            )
        return pd.read_csv(self.csv_path, parse_dates=["pickup", "dropoff"])

    # ------------------------------------------------------------------
    # Cleaning (real data, real problems)
    # ------------------------------------------------------------------
    @staticmethod
    def clean(raw_df: pd.DataFrame) -> pd.DataFrame:
        """Clean the raw trips data and engineer analysis-ready columns.

        Real issues in this dataset:
        - A small number of trips have distance <= 0 (GPS/meter error) -> dropped
        - `payment`, `pickup_zone`, `dropoff_zone`, and the borough columns
          have some missing values -> dropped (they're a small fraction and
          borough/zone are needed for the geographic analysis)
        - Cash tips are recorded as exactly $0.00 for every cash trip -- not
          because cash customers never tip, but because cash tips simply
          aren't captured by the meter system. This is flagged, not silently
          treated as "cash customers don't tip."
        """
        df = raw_df.dropna(subset=[
            "payment", "pickup_zone", "dropoff_zone", "pickup_borough", "dropoff_borough",
        ])
        df = df[df["distance"] > 0]

        df = df.copy()
        df["trip_duration_min"] = (
            (df["dropoff"] - df["pickup"]).dt.total_seconds() / 60
        ).round(1)
        df["pickup_hour"] = df["pickup"].dt.hour
        df["tip_pct"] = (df["tip"] / df["fare"].replace(0, pd.NA) * 100).round(1)

        return df.reset_index(drop=True)

    # ------------------------------------------------------------------
    # Overview
    # ------------------------------------------------------------------
    def data_quality_summary(self) -> dict:
        """What cleaning actually removed, for transparency."""
        return {
            "raw_rows": len(self.raw_df),
            "clean_rows": len(self.df),
            "rows_dropped": len(self.raw_df) - len(self.df),
        }

    def overview(self) -> dict:
        return {
            "total_trips": len(self.df),
            "date_range": (self.df["pickup"].min().date(), self.df["pickup"].max().date()),
            "total_revenue": round(self.df["total"].sum(), 2),
            "avg_fare": round(self.df["fare"].mean(), 2),
            "avg_trip_duration_min": round(self.df["trip_duration_min"].mean(), 1),
            "avg_distance_miles": round(self.df["distance"].mean(), 2),
        }

    # ------------------------------------------------------------------
    # Business questions
    # ------------------------------------------------------------------
    def revenue_by_borough(self) -> pd.DataFrame:
        """Which pickup boroughs generate the most trips and revenue?"""
        return (
            self.df.groupby("pickup_borough")
            .agg(trips=("total", "count"), total_revenue=("total", "sum"), avg_fare=("fare", "mean"))
            .sort_values("total_revenue", ascending=False)
            .round(2)
        )

    def tip_behavior_by_payment(self) -> pd.DataFrame:
        """Average tip and tip % by payment type.

        Note: cash tips are structurally unrecorded (always $0 in this
        data), so this comparison is only meaningful for credit-card
        trips; cash rows are included to make that limitation visible,
        not to imply cash customers don't tip.
        """
        return (
            self.df.groupby("payment")
            .agg(trips=("total", "count"), avg_tip=("tip", "mean"), avg_tip_pct=("tip_pct", "mean"))
            .round(2)
        )

    def distance_fare_correlation(self) -> float:
        """How strongly does trip distance predict the fare?"""
        return round(self.df["distance"].corr(self.df["fare"]), 3)

    def peak_hours(self, n: int = 5) -> pd.DataFrame:
        """The busiest pickup hours by trip count and average fare."""
        return (
            self.df.groupby("pickup_hour")
            .agg(trips=("total", "count"), avg_fare=("fare", "mean"))
            .sort_values("trips", ascending=False)
            .round(2)
            .head(n)
        )

    def borough_pair_durations(self, n: int = 5) -> pd.DataFrame:
        """The slowest average trip durations by pickup->dropoff borough pair
        (with a minimum trip count, so one-off outliers don't dominate)."""
        grouped = (
            self.df.groupby(["pickup_borough", "dropoff_borough"])
            .agg(trips=("trip_duration_min", "count"), avg_duration_min=("trip_duration_min", "mean"))
            .round(1)
        )
        return grouped[grouped["trips"] >= 10].sort_values("avg_duration_min", ascending=False).head(n)

    # ------------------------------------------------------------------
    # Findings and recommendations
    # ------------------------------------------------------------------
    def key_findings(self) -> list[str]:
        findings = []

        by_borough = self.revenue_by_borough()
        findings.append(
            f"{by_borough.index[0]} generates the most revenue "
            f"(${by_borough.iloc[0]['total_revenue']:,.0f} across {int(by_borough.iloc[0]['trips'])} trips)."
        )

        corr = self.distance_fare_correlation()
        findings.append(
            f"Distance and fare are strongly correlated (r={corr}), confirming fares "
            f"are priced consistently with distance rather than erratically."
        )

        tip_stats = self.tip_behavior_by_payment()
        if "credit card" in tip_stats.index:
            findings.append(
                f"Credit-card trips average a {tip_stats.loc['credit card', 'avg_tip_pct']}% tip; "
                f"cash tips show as $0.00 in this data because the meter system doesn't capture "
                f"cash gratuities, not because cash riders don't tip -- a data-quality caveat worth "
                f"flagging before drawing conclusions about payment-type tipping behavior."
            )

        peak = self.peak_hours(1)
        findings.append(
            f"Hour {int(peak.index[0])}:00 is the single busiest pickup hour, "
            f"with {int(peak.iloc[0]['trips'])} trips."
        )

        quality = self.data_quality_summary()
        findings.append(
            f"{quality['rows_dropped']} of {quality['raw_rows']} raw trip records "
            f"({quality['rows_dropped'] / quality['raw_rows'] * 100:.1f}%) were dropped during "
            f"cleaning due to missing borough/zone data or non-positive trip distances."
        )

        return findings

    def recommendations(self) -> list[str]:
        by_borough = self.revenue_by_borough()
        top_borough = by_borough.index[0]
        low_borough = by_borough.index[-1]

        return [
            f"Prioritize driver availability and surge coverage in {top_borough}, "
            f"the highest-revenue pickup borough, during peak hours.",
            f"Investigate low trip volume in {low_borough} -- it may reflect genuinely "
            f"low demand, or a driver-supply gap worth testing with targeted incentives.",
            "Treat payment-type tip comparisons with caution in any future analysis: "
            "cash tips are not recorded here, so tip-based performance metrics should "
            "be computed on credit-card trips only, or the payment gap will look like "
            "a behavioral difference when it is really a data-collection gap.",
            "Since fare tracks distance closely, focus revenue-growth efforts on trip "
            "volume and trip length (e.g. airport/outer-borough routes) rather than "
            "per-mile pricing changes, which appear to already be applied consistently.",
        ]

    # ------------------------------------------------------------------
    # Console report
    # ------------------------------------------------------------------
    def print_report(self) -> None:
        overview = self.overview()
        quality = self.data_quality_summary()

        print("=" * 70)
        print("CAPSTONE CASE STUDY: NYC TAXI TRIPS (MARCH 2019)")
        print("=" * 70)

        print(f"\nRaw records: {quality['raw_rows']}  |  Clean records: {quality['clean_rows']}  "
              f"|  Dropped: {quality['rows_dropped']}")
        print(f"Date range: {overview['date_range'][0]} -> {overview['date_range'][1]}")
        print(f"Total trips: {overview['total_trips']}")
        print(f"Total revenue: ${overview['total_revenue']:,.2f}")
        print(f"Avg fare: ${overview['avg_fare']:,.2f}  |  "
              f"Avg distance: {overview['avg_distance_miles']} mi  |  "
              f"Avg duration: {overview['avg_trip_duration_min']} min")

        print("\nRevenue by pickup borough:")
        print(self.revenue_by_borough().to_string())

        print("\nTip behavior by payment type:")
        print(self.tip_behavior_by_payment().to_string())

        print("\nBusiest pickup hours:")
        print(self.peak_hours(5).to_string())

        print("\nSlowest borough-pair routes (min. 10 trips):")
        print(self.borough_pair_durations(5).to_string())

        print("\nKey findings:")
        for i, finding in enumerate(self.key_findings(), start=1):
            print(f"  {i}. {finding}")

        print("\nRecommendations:")
        for i, rec in enumerate(self.recommendations(), start=1):
            print(f"  {i}. {rec}")
        print("=" * 70)


if __name__ == "__main__":
    analysis = TaxiAnalysis()
    analysis.print_report()
