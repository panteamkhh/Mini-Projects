"""
Day 18 - Insight Report Generator

Turns raw sales data into a single, self-contained HTML report that
reads like something an analyst would actually hand to a
stakeholder: KPIs, embedded charts, an anomaly flag, and a written
narrative — not just tables of numbers.

Run directly to build the report:
    python main.py
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from jinja2 import Template

REPORT_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{{ title }}</title>
<style>
  body { font-family: -apple-system, Segoe UI, Roboto, Arial, sans-serif;
         max-width: 900px; margin: 40px auto; color: #1a1a2e; line-height: 1.5; }
  h1 { color: #2E5EAA; }
  h2 { border-bottom: 2px solid #2E5EAA; padding-bottom: 6px; margin-top: 40px; }
  .kpi-grid { display: flex; gap: 20px; flex-wrap: wrap; margin: 20px 0; }
  .kpi-card { background: #f4f6fb; border-radius: 10px; padding: 16px 24px; flex: 1 1 180px; }
  .kpi-label { font-size: 13px; color: #555; text-transform: uppercase; }
  .kpi-value { font-size: 26px; font-weight: bold; color: #2E5EAA; }
  .insight { background: #fff8e6; border-left: 4px solid #E8A33D; padding: 12px 18px;
             margin: 12px 0; border-radius: 4px; }
  .anomaly { background: #fdecea; border-left: 4px solid #D62828; padding: 12px 18px;
             margin: 12px 0; border-radius: 4px; }
  img { max-width: 100%; border-radius: 8px; margin: 12px 0; }
  footer { margin-top: 50px; font-size: 12px; color: #888; }
</style>
</head>
<body>
  <h1>{{ title }}</h1>
  <p>{{ subtitle }}</p>

  <h2>Key Metrics</h2>
  <div class="kpi-grid">
    {% for label, value in kpis.items() %}
    <div class="kpi-card">
      <div class="kpi-label">{{ label }}</div>
      <div class="kpi-value">{{ value }}</div>
    </div>
    {% endfor %}
  </div>

  <h2>Revenue Trend</h2>
  <img src="data:image/png;base64,{{ trend_chart }}" alt="Revenue trend chart">

  <h2>Revenue by Category</h2>
  <img src="data:image/png;base64,{{ category_chart }}" alt="Revenue by category chart">

  <h2>Key Insights</h2>
  {% for insight in insights %}
  <div class="insight">{{ insight }}</div>
  {% endfor %}

  {% if anomalies %}
  <h2>Anomalies Detected</h2>
  {% for anomaly in anomalies %}
  <div class="anomaly">{{ anomaly }}</div>
  {% endfor %}
  {% endif %}

  <footer>Generated automatically from {{ n_rows }} order records.</footer>
</body>
</html>
"""


@dataclass
class Insight:
    """One narrative finding, kept separate from its text for testability."""
    text: str


class InsightReportGenerator:
    """Builds a narrative, chart-embedded HTML sales report."""

    def __init__(self, csv_path: str | Path = "data/quarterly_sales.csv") -> None:
        self.csv_path = Path(csv_path)
        self.df: pd.DataFrame = self._load()

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------
    def _load(self) -> pd.DataFrame:
        if not self.csv_path.exists():
            raise FileNotFoundError(
                f"Dataset not found at {self.csv_path}. "
                "Run `python generate_data.py` first."
            )
        return pd.read_csv(self.csv_path, parse_dates=["order_date"])

    # ------------------------------------------------------------------
    # KPIs
    # ------------------------------------------------------------------
    def compute_kpis(self) -> dict:
        return {
            "Total Revenue": f"${self.df['revenue'].sum():,.0f}",
            "Total Orders": f"{len(self.df):,}",
            "Avg Order Value": f"${self.df['revenue'].mean():,.2f}",
            "Top Region": self.df.groupby("region")["revenue"].sum().idxmax(),
        }

    # ------------------------------------------------------------------
    # Anomaly detection
    # ------------------------------------------------------------------
    def detect_anomalies(self, z_threshold: float = 2.0) -> list[Insight]:
        """Flag category/month combos whose average order value is an
        outlier (by z-score) relative to that category's typical months."""
        monthly_avg = (
            self.df.assign(month=self.df["order_date"].dt.strftime("%Y-%m"))
            .groupby(["product_category", "month"])["revenue"]
            .mean()
            .reset_index()
        )

        anomalies = []
        for category, group in monthly_avg.groupby("product_category"):
            mean, std = group["revenue"].mean(), group["revenue"].std()
            if std == 0 or np.isnan(std):
                continue
            group = group.assign(z=(group["revenue"] - mean) / std)
            outliers = group[group["z"].abs() >= z_threshold]
            for _, row in outliers.iterrows():
                direction = "spike" if row["z"] > 0 else "drop"
                anomalies.append(Insight(
                    f"{category} had an unusual revenue {direction} in {row['month']} "
                    f"(avg order value ${row['revenue']:.2f}, z-score {row['z']:.2f})."
                ))

        return anomalies

    # ------------------------------------------------------------------
    # Insights
    # ------------------------------------------------------------------
    def generate_insights(self) -> list[Insight]:
        insights = []

        by_category = self.df.groupby("product_category")["revenue"].sum().sort_values(ascending=False)
        insights.append(Insight(
            f"{by_category.index[0]} is the top-earning category with "
            f"${by_category.iloc[0]:,.0f} in total revenue."
        ))

        by_region = self.df.groupby("region")["revenue"].sum().sort_values(ascending=False)
        insights.append(Insight(
            f"{by_region.index[0]} is the strongest region, generating "
            f"${by_region.iloc[0]:,.0f} in total revenue."
        ))

        monthly = self.df.set_index("order_date")["revenue"].resample("ME").sum()
        if len(monthly) >= 2:
            change_pct = (monthly.iloc[-1] - monthly.iloc[-2]) / monthly.iloc[-2] * 100
            direction = "increased" if change_pct >= 0 else "decreased"
            insights.append(Insight(
                f"Revenue {direction} by {abs(change_pct):.1f}% in the most recent month "
                f"compared to the month before."
            ))

        by_segment = self.df.groupby("customer_segment")["revenue"].mean().sort_values(ascending=False)
        insights.append(Insight(
            f"{by_segment.index[0]} customers place the highest-value orders on average "
            f"(${by_segment.iloc[0]:,.2f})."
        ))

        return insights

    # ------------------------------------------------------------------
    # Charts (rendered to base64 so the HTML file is fully self-contained)
    # ------------------------------------------------------------------
    @staticmethod
    def _fig_to_base64(fig: plt.Figure) -> str:
        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=130, bbox_inches="tight")
        plt.close(fig)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    def _revenue_trend_chart(self) -> str:
        monthly = self.df.set_index("order_date")["revenue"].resample("ME").sum()
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.plot(monthly.index, monthly.values, marker="o", color="#2E5EAA")
        ax.set_title("Monthly Revenue")
        ax.set_ylabel("Revenue ($)")
        fig.autofmt_xdate()
        fig.tight_layout()
        return self._fig_to_base64(fig)

    def _revenue_by_category_chart(self) -> str:
        by_category = self.df.groupby("product_category")["revenue"].sum().sort_values()
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.barh(by_category.index, by_category.values, color="#4C956C")
        ax.set_title("Revenue by Category")
        ax.set_xlabel("Revenue ($)")
        fig.tight_layout()
        return self._fig_to_base64(fig)

    # ------------------------------------------------------------------
    # Render
    # ------------------------------------------------------------------
    def render_html(self, output_path: str | Path = "output/report.html") -> Path:
        """Build the full HTML report and save it. Returns the saved path."""
        template = Template(REPORT_TEMPLATE)
        html = template.render(
            title="Sales Insight Report",
            subtitle=f"Automated analysis of {len(self.df):,} orders across "
                     f"{self.df['order_date'].dt.year.iloc[0]}.",
            kpis=self.compute_kpis(),
            trend_chart=self._revenue_trend_chart(),
            category_chart=self._revenue_by_category_chart(),
            insights=[i.text for i in self.generate_insights()],
            anomalies=[a.text for a in self.detect_anomalies()],
            n_rows=len(self.df),
        )

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html, encoding="utf-8")
        return output_path


if __name__ == "__main__":
    generator = InsightReportGenerator()
    saved_path = generator.render_html()
    print(f"Saved insight report to {saved_path}")
