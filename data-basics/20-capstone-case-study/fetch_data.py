"""
Day 20 - Capstone Case Study
Fetches the real NYC taxi trips dataset (~6,400 trips, March 2019)
and saves it locally as data/nyc_taxis.csv, so the rest of the
project runs offline and reproducibly from that point on.

This is a genuine, publicly available dataset (not synthetic) —
distributed via the seaborn-data repository, the same one used by
seaborn.load_dataset("taxis"). Unlike Days 11-19, this project's
whole point is analyzing real, messy, unglamorous data end to end.
"""

import pandas as pd
import seaborn as sns


def fetch_dataset() -> pd.DataFrame:
    """Download the real NYC taxis dataset."""
    return sns.load_dataset("taxis")


if __name__ == "__main__":
    df = fetch_dataset()
    df.to_csv("data/nyc_taxis.csv", index=False)
    print(f"Wrote {len(df)} real trip records to data/nyc_taxis.csv")
