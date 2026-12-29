"""Reusable Matplotlib and Seaborn charts for the analysis outputs."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile

MPL_CONFIG_DIR = Path(tempfile.gettempdir()) / "food_delivery_analytics_matplotlib"
MPL_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CONFIG_DIR))

import matplotlib
from matplotlib.figure import Figure

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

sns.set_theme(style="whitegrid", palette="deep")


def _save(fig: Figure, output_dir: Path, name: str) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output_dir / name, dpi=160, bbox_inches="tight")
    plt.close(fig)


def create_charts(orders: pd.DataFrame, restaurants: pd.DataFrame,
                delivery: pd.DataFrame, reviews: pd.DataFrame,
                output_dir: Path) -> list[Path]:
    """Create a set of readable PNG charts from clean relational tables."""
    completed = orders[orders["order_status"] != "Cancelled"].copy()
    completed["month"] = completed["order_date"].dt.to_period("M").astype(str)
    monthly = completed.groupby("month")["order_amount"].sum().reset_index()

    fig, ax = plt.subplots(figsize=(10, 5))
    sns.lineplot(data=monthly, x="month", y="order_amount", marker="o", ax=ax, color="#f47b20")
    ax.set(title="Monthly Revenue (Delivered Orders)", xlabel="Month", ylabel="Revenue (INR)")
    ax.tick_params(axis="x", rotation=45)
    _save(fig, output_dir, "monthly_revenue.png")

    category = completed.groupby("food_category")["order_id"].count().sort_values()
    fig, ax = plt.subplots(figsize=(9, 5))
    category.plot.barh(ax=ax, color="#17324d")
    ax.set(title="Orders by Food Category", xlabel="Orders", ylabel="")
    _save(fig, output_dir, "orders_by_category.png")

    restaurant_sales = (completed.groupby("restaurant_id")["order_amount"].sum()
                        .sort_values(ascending=False).head(10).rename("revenue")
                        .reset_index().merge(restaurants[["restaurant_id", "restaurant_name"]],
                                            on="restaurant_id"))
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=restaurant_sales, x="revenue", y="restaurant_name", ax=ax, color="#f47b20")
    ax.set(title="Top 10 Restaurants by Revenue", xlabel="Revenue (INR)", ylabel="")
    _save(fig, output_dir, "top_restaurants.png")

    daily = completed.set_index("order_date").resample("D")["order_id"].count()
    fig, ax = plt.subplots(figsize=(11, 4))
    daily.plot(ax=ax, color="#17324d", linewidth=0.8)
    ax.set(title="Daily Delivered Orders", xlabel="Date", ylabel="Orders")
    _save(fig, output_dir, "daily_orders.png")

    payment = completed["payment_method"].value_counts()
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.pie(payment.to_numpy(), labels=payment.index.astype(str).tolist(),
           autopct="%1.0f%%", startangle=90)
    ax.set(title="Payment Method Distribution")
    _save(fig, output_dir, "payment_methods.png")

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.histplot(data=delivery, x="delivery_time_minutes", bins=20, ax=ax,
                color="#f47b20", kde=True)
    ax.set(title="Delivery Time Distribution", xlabel="Minutes", ylabel="Deliveries")
    _save(fig, output_dir, "delivery_times.png")

    fig, ax = plt.subplots(figsize=(7, 4))
    sns.countplot(data=reviews, x="rating", ax=ax, color="#17324d")
    ax.set(title="Customer Review Ratings", xlabel="Rating (1-5)", ylabel="Reviews")
    _save(fig, output_dir, "customer_ratings.png")
    return [output_dir / name for name in (
        "monthly_revenue.png", "orders_by_category.png", "top_restaurants.png",
        "daily_orders.png", "payment_methods.png", "delivery_times.png",
        "customer_ratings.png",
    )]
