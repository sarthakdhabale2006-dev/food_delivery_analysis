"""Run the food-delivery EDA, export dashboard data, charts, and insights."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data_cleaning import (
    clean_datasets,
    load_datasets,
    missing_value_report,
    outlier_report,
    validate_datasets,
)
from src.visualization import create_charts

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = PROJECT_ROOT / "reports"
CHART_DIR = REPORT_DIR / "charts"
FRONTEND_DATA = PROJECT_ROOT / "frontend" / "data" / "dashboard_data.json"


def _build_dashboard_payload(tables: dict[str, pd.DataFrame]) -> dict:
    orders = tables["orders"].merge(
        tables["restaurants"][["restaurant_id", "restaurant_name", "city"]],
        on="restaurant_id", how="left",
    ).merge(
        tables["delivery"][["order_id", "delivery_time_minutes", "delivery_distance_km"]],
        on="order_id", how="left",
    ).merge(
        tables["reviews"][["order_id", "rating"]].drop_duplicates("order_id"),
        on="order_id", how="left",
    )
    orders["order_date"] = orders["order_date"].dt.strftime("%Y-%m-%d")
    orders["month"] = orders["order_date"].str[:7]
    numeric = ["quantity", "order_amount", "delivery_time_minutes", "delivery_distance_km", "rating"]
    for column in numeric:
        orders[column] = pd.to_numeric(orders[column], errors="coerce")
    records = orders.astype(object).where(pd.notna(orders), None).to_dict(orient="records")
    return {
        "synthetic": True,
        "records": records,
        "cities": sorted(orders["city"].dropna().unique().tolist()),
        "restaurants": sorted(orders["restaurant_name"].dropna().unique().tolist()),
        "categories": sorted(orders["food_category"].dropna().unique().tolist()),
        "statuses": sorted(orders["order_status"].dropna().unique().tolist()),
    }


def _write_insights(tables: dict[str, pd.DataFrame], validation: dict[str, int]) -> None:
    orders = tables["orders"]
    delivery = tables["delivery"].merge(orders[["order_id", "order_status"]], on="order_id")
    reviews = tables["reviews"]
    completed = orders[orders["order_status"] != "Cancelled"]
    revenue = completed["order_amount"].sum()
    delayed_pct = (orders["order_status"].eq("Delayed").mean() * 100)
    cancellation_pct = (orders["order_status"].eq("Cancelled").mean() * 100)
    average_delivery = delivery["delivery_time_minutes"].mean()
    average_rating = reviews["rating"].mean()
    avg_order_value = completed["order_amount"].mean()
    city_sales = (completed.merge(tables["restaurants"][["restaurant_id", "city"]],
                                  on="restaurant_id")
                  .groupby("city")["order_amount"].sum().sort_values(ascending=False))
    top_restaurant = (completed.groupby("restaurant_id")["order_amount"].sum()
                      .sort_values(ascending=False).index[0])
    restaurant_name = tables["restaurants"].set_index("restaurant_id").loc[
        top_restaurant, "restaurant_name"
    ]
    top_category = completed["food_category"].value_counts().index[0]
    repeat_pct = (orders.groupby("customer_id")["order_id"].count().gt(1).mean() * 100)

    text = f"""# Business Insights

> **Synthetic sample data:** These figures describe the reproducible generated dataset, not a real delivery business. Re-run `python -m src.data_analysis` after regenerating data to refresh this report.

## Executive summary

- **{len(orders):,} orders** across **{orders['customer_id'].nunique():,} customers** and **{orders['restaurant_id'].nunique():,} restaurants**.
- **INR {revenue:,.0f} delivered-order revenue**; cancelled orders are excluded. Average delivered order value is **INR {avg_order_value:,.0f}**.
- Average completed delivery time is **{average_delivery:.1f} minutes**; **{delayed_pct:.1f}%** of all orders have delayed status.
- Cancellation rate is **{cancellation_pct:.1f}%**. Average submitted review rating is **{average_rating:.2f}/5**.

## Findings to investigate

1. **Demand mix:** {top_category} is the most frequently ordered category. Compare its sales and margin before expanding the menu.
2. **Restaurant performance:** {restaurant_name} leads by delivered-order revenue in this sample. Compare the result with order volume and customer ratings before using it as a partner ranking.
3. **Customer retention:** {repeat_pct:.1f}% of active customers in this sample placed more than one order. Use this as a baseline for retention experiments, not as a real-world benchmark.
4. **Delivery operations:** Review delayed orders by city, restaurant, and time period to locate operational bottlenecks; cancellations and missing delivery-time values are excluded from the delivery-time average.
5. **Geography:** {city_sales.index[0]} has the largest delivered-order sales in this sample. Check this alongside city-level restaurant coverage and order count.

## Data quality and scope

- Data is generated with seed `2025`; it covers order dates from 2025-01-01 through 2025-12-31.
- All order, delivery, restaurant, customer, and review links were validated. Row counts: {', '.join(f'{name} {count:,}' for name, count in validation.items())}.
- Delivery durations are blank for cancelled orders; review records are a sample of completed orders.
- No causal claims should be inferred from these simulated results.

## Charts

See the PNG files in `charts/` or open the interactive dashboard from `frontend/index.html`.
"""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "business_insights.md").write_text(text, encoding="utf-8")


def run_analysis() -> dict[str, float | int]:
    raw = load_datasets()
    missing = missing_value_report(raw)
    cleaned = clean_datasets(raw)
    validation = validate_datasets(cleaned)
    orders = cleaned["orders"]
    completed = orders[orders["order_status"] != "Cancelled"]

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    missing.to_csv(REPORT_DIR / "missing_values.csv", index=False)
    outlier_report(orders, ["order_amount"]).to_csv(REPORT_DIR / "outliers.csv", index=False)
    create_charts(
        orders, cleaned["restaurants"], cleaned["delivery"], cleaned["reviews"], CHART_DIR
    )
    FRONTEND_DATA.parent.mkdir(parents=True, exist_ok=True)
    FRONTEND_DATA.write_text(
        json.dumps(_build_dashboard_payload(cleaned), ensure_ascii=False),
        encoding="utf-8",
    )
    _write_insights(cleaned, validation)
    summary: dict[str, float | int] = {
        "total_orders": len(orders),
        "delivered_revenue_inr": round(float(completed["order_amount"].sum()), 2),
        "average_order_value_inr": round(float(completed["order_amount"].mean()), 2),
        "average_delivery_minutes": round(float(cleaned["delivery"]["delivery_time_minutes"].mean()), 2),
        "cancellation_rate_percent": round(float(orders["order_status"].eq("Cancelled").mean() * 100), 2),
        "average_customer_rating": round(float(cleaned["reviews"]["rating"].mean()), 2),
    }
    print("Data validation passed:", validation)
    print("Missing values:", int(missing["missing_count"].sum()), "cells (cancelled delivery times are expected).")
    for metric, value in summary.items():
        print(f"{metric}: {value}")
    print(f"Charts and reports written to {REPORT_DIR}")
    print(f"Interactive dashboard data written to {FRONTEND_DATA}")
    return summary


if __name__ == "__main__":
    run_analysis()
