# Day 20 — Capstone Case Study: NYC Taxi Trips (March 2019)

The final project of the `data-basics/` track, and the one meant to
anchor the portfolio: a full, end-to-end analysis of a **real**
dataset (not synthetic) — cleaning, exploratory analysis, business
questions, and data-backed recommendations, using every skill built
across Days 11-19.

---

## About the data

**~6,400 real NYC taxi trips from March 2019** — pickup/dropoff
times and locations, fare, tip, tolls, payment type, and borough —
distributed via the public [seaborn-data](https://github.com/mwaskom/seaborn-data)
repository (the same dataset behind `seaborn.load_dataset("taxis")`).
`fetch_data.py` downloads it once and saves it locally as
`data/nyc_taxis.csv`, so everything after that runs offline.

---

## Business questions answered

1. **Which boroughs drive the most revenue and trip volume?**
2. **Does trip distance reliably predict fare?** (checking whether
   pricing is consistent or erratic)
3. **How does tipping differ by payment type** — and what's the
   catch? (see below)
4. **When are the busiest hours of the day?**
5. **Which pickup→dropoff borough pairs take the longest, on
   average?**

---

## A real data-quality finding, not a synthetic one

Credit-card tips average **23.85%**; cash tips show as **exactly
$0.00 for every single cash trip**. That's not because cash riders
never tip — it's because the meter system simply doesn't capture
cash gratuities. Treating that gap as a "payment type affects
tipping" finding would be a real analytical mistake. This project
surfaces the limitation explicitly instead of quietly presenting a
misleading comparison — the kind of judgment call a hiring manager
is actually looking for.

---

## Key concepts used (bringing Days 11-19 together)

- **Cleaning real, messy data**: missing boroughs/zones/payment
  types, invalid (≤0) trip distances — dropped with a transparent
  before/after count (`data_quality_summary()`), not silently
  discarded (Day 12)
- **EDA and correlation analysis**: distance-vs-fare correlation,
  peak-hour trip volume (Day 13)
- **Visualization**: revenue-by-borough and trips-by-hour charts
  (`make_charts.py`) (Day 14)
- **Group-based aggregation** the way SQL `GROUP BY` would (Day 15)
- **Statistical caution**: recognizing a data-collection artifact
  (cash tips) rather than mistaking it for a behavioral signal (Day 17)
- **Narrative findings and recommendations**, not just tables (Day 18)
- Clean, type-hinted, fully-tested OOP design consistent with every
  other day in this repo

---

## Key findings (sample)

- Manhattan generates the most revenue (~$86.5K across 5,214 trips)
- Distance and fare are strongly correlated (r=0.96) — pricing is consistent
- 6pm is the single busiest pickup hour
- ~2% of raw records were dropped during cleaning (missing geography, invalid distance)

## Recommendations (sample)

- Prioritize driver availability in Manhattan during peak hours
- Investigate low trip volume in the Bronx — genuine low demand vs. a supply gap
- Compute tip-based metrics on credit-card trips only, given the cash-tip data gap
- Focus revenue growth on trip volume/length rather than per-mile pricing, which
  already tracks distance consistently

---

## How to run

```bash
python fetch_data.py     # downloads the real dataset once
python main.py            # full console case-study report
python make_charts.py     # saves charts/revenue_by_borough.png and charts/trips_by_hour.png
```

## How to test

```bash
pip install -r ../../requirements.txt
pytest test_main.py
```
