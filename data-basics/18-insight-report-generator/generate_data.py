"""
Day 18 - Insight Report Generator
Generates a reproducible year of sales data (data/quarterly_sales.csv)
with one deliberate anomaly injected — an unusual revenue spike for
one category in one month (e.g. simulating a promotion) — so the
anomaly-detection logic in main.py has something real to find,
instead of only ever reporting "no anomalies."
"""

import numpy as np
import pandas as pd

RANDOM_SEED = 18
N_ROWS = 900

REGIONS = ["North", "South", "East", "West"]
SEGMENTS = ["Consumer", "Corporate", "Small Business"]
CATEGORIES = ["Electronics", "Office Supplies", "Furniture", "Apparel"]

CATEGORY_BASE = {"Electronics": 220, "Office Supplies": 40, "Furniture": 380, "Apparel": 60}

# The deliberate anomaly: Electronics got an unusual promo boost in June.
ANOMALY_CATEGORY = "Electronics"
ANOMALY_MONTH = "2024-06"
ANOMALY_MULTIPLIER = 2.6


def generate_dataset(n_rows: int = N_ROWS, seed: int = RANDOM_SEED) -> pd.DataFrame:
    """Build a synthetic year of sales data with one injected anomaly month."""
    rng = np.random.default_rng(seed)

    dates = pd.to_datetime("2024-01-01") + pd.to_timedelta(
        rng.integers(0, 365, size=n_rows), unit="D"
    )
    category = rng.choice(CATEGORIES, size=n_rows, p=[0.3, 0.25, 0.25, 0.2])
    region = rng.choice(REGIONS, size=n_rows)
    segment = rng.choice(SEGMENTS, size=n_rows, p=[0.5, 0.3, 0.2])

    quantity = rng.integers(1, 8, size=n_rows)
    base = np.array([CATEGORY_BASE[c] for c in category])
    revenue = (base * rng.uniform(0.75, 1.25, size=n_rows) * quantity / 3)

    # Inject the anomaly: boost revenue for the target category/month combo.
    month_str = dates.strftime("%Y-%m")
    anomaly_mask = (category == ANOMALY_CATEGORY) & (month_str == ANOMALY_MONTH)
    revenue = np.where(anomaly_mask, revenue * ANOMALY_MULTIPLIER, revenue)

    df = pd.DataFrame({
        "order_id": [f"ORD-{i:05d}" for i in range(1, n_rows + 1)],
        "order_date": dates,
        "region": region,
        "product_category": category,
        "customer_segment": segment,
        "quantity": quantity,
        "revenue": revenue.round(2),
    })

    return df.sort_values("order_date").reset_index(drop=True)


if __name__ == "__main__":
    dataset = generate_dataset()
    dataset.to_csv("data/quarterly_sales.csv", index=False)
    print(f"Wrote {len(dataset)} rows to data/quarterly_sales.csv")
