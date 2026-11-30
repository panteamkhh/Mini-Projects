"""
Day 20 - Capstone Case Study: chart generation

Generates the two supporting charts referenced in the capstone
README: revenue by borough, and busiest pickup hours.
Kept separate from main.py so main.py's TaxiAnalysis stays pure
data logic, independently testable without a plotting backend.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt

from main import TaxiAnalysis


def save_charts(analysis: TaxiAnalysis, output_dir: str | Path = "charts") -> list[Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    saved = []

    # Revenue by borough
    by_borough = analysis.revenue_by_borough().sort_values("total_revenue")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(by_borough.index, by_borough["total_revenue"], color="#F4A300")
    ax.set_title("Total Revenue by Pickup Borough")
    ax.set_xlabel("Total Revenue ($)")
    fig.tight_layout()
    path = output_dir / "revenue_by_borough.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    saved.append(path)

    # Trips by hour of day
    by_hour = analysis.df.groupby("pickup_hour").size().sort_index()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(by_hour.index, by_hour.values, color="#2E5EAA")
    ax.set_title("Trips by Pickup Hour")
    ax.set_xlabel("Hour of Day")
    ax.set_ylabel("Number of Trips")
    fig.tight_layout()
    path = output_dir / "trips_by_hour.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    saved.append(path)

    return saved


if __name__ == "__main__":
    analysis = TaxiAnalysis()
    paths = save_charts(analysis)
    print("Saved charts:")
    for path in paths:
        print(f"  - {path}")
