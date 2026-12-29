"""Load, clean, and validate the project's related CSV datasets."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = PROJECT_ROOT / "dataset"


def load_datasets(data_dir: Path = DATASET_DIR) -> dict[str, pd.DataFrame]:
    """Load all expected CSV tables and normalize their date columns."""
    tables: dict[str, pd.DataFrame] = {}
    for name in ("customers", "restaurants", "orders", "delivery", "reviews"):
        path = data_dir / f"{name}.csv"
        if not path.is_file():
            raise FileNotFoundError(f"Required dataset is missing: {path}")
        tables[name] = pd.read_csv(path)

    for table, columns in {
        "customers": ["signup_date"],
        "orders": ["order_date"],
        "delivery": ["delivery_date"],
        "reviews": ["review_date"],
    }.items():
        for column in columns:
            tables[table][column] = pd.to_datetime(tables[table][column], errors="coerce")

    for table, columns in {
        "customers": ["age"],
        "restaurants": ["average_rating"],
        "orders": ["quantity", "order_amount"],
        "delivery": ["delivery_distance_km", "delivery_time_minutes"],
        "reviews": ["rating"],
    }.items():
        for column in columns:
            tables[table][column] = pd.to_numeric(tables[table][column], errors="coerce")
    return tables


def clean_datasets(tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Drop duplicate rows, trim text values, and retain nullable delivery times."""
    cleaned: dict[str, pd.DataFrame] = {}
    for name, frame in tables.items():
        result = frame.drop_duplicates().copy()
        for column in result.select_dtypes(include="object").columns:
            result[column] = result[column].str.strip()
        cleaned[name] = result
    return cleaned


def validate_datasets(tables: dict[str, pd.DataFrame]) -> dict[str, int]:
    """Check primary keys, foreign keys, domain rules, and report row counts."""
    required_tables = {"customers", "restaurants", "orders", "delivery", "reviews"}
    missing_tables = required_tables.difference(tables)
    if missing_tables:
        raise ValueError(f"Missing tables: {', '.join(sorted(missing_tables))}")

    key_columns = {
        "customers": "customer_id",
        "restaurants": "restaurant_id",
        "orders": "order_id",
        "delivery": "delivery_id",
        "reviews": "review_id",
    }
    for table, key in key_columns.items():
        if tables[table][key].isna().any() or tables[table][key].duplicated().any():
            raise ValueError(f"{table}.{key} must contain unique, non-null values.")

    checks = [
        ("orders", "customer_id", "customers", "customer_id"),
        ("orders", "restaurant_id", "restaurants", "restaurant_id"),
        ("delivery", "order_id", "orders", "order_id"),
        ("reviews", "order_id", "orders", "order_id"),
        ("reviews", "customer_id", "customers", "customer_id"),
    ]
    for child, child_key, parent, parent_key in checks:
        invalid = ~tables[child][child_key].isin(tables[parent][parent_key])
        if invalid.any():
            raise ValueError(
                f"{child}.{child_key} contains {int(invalid.sum())} invalid references."
            )

    orders = tables["orders"]
    if not orders["order_status"].isin(["Delivered", "Delayed", "Cancelled"]).all():
        raise ValueError("orders.order_status contains an unsupported status.")
    if (orders["order_amount"] < 0).any() or (orders["quantity"] <= 0).any():
        raise ValueError("Order amounts must be non-negative and quantities positive.")
    dates = orders["order_date"].dropna()
    if not dates.empty and not dates.dt.year.eq(2025).all():
        raise ValueError("All generated order dates must fall in 2025.")
    if not tables["delivery"]["order_id"].is_unique:
        raise ValueError("Each order must have exactly one delivery record.")
    if set(tables["delivery"]["order_id"]) != set(orders["order_id"]):
        raise ValueError("Every order must have exactly one matching delivery record.")
    if not tables["reviews"]["order_id"].is_unique:
        raise ValueError("Each order may have at most one review.")
    review_order_customers = tables["reviews"].merge(
        orders[["order_id", "customer_id"]],
        on="order_id",
        how="left",
        suffixes=("_review", "_order"),
        validate="one_to_one",
    )
    if not review_order_customers["customer_id_review"].eq(
        review_order_customers["customer_id_order"]
    ).all():
        raise ValueError("Review customer IDs must match the reviewed order's customer.")
    if not tables["reviews"]["rating"].between(1, 5).all():
        raise ValueError("Review ratings must be between 1 and 5.")
    expected_status = orders.set_index("order_id")["order_status"]
    delivery_status = tables["delivery"].set_index("order_id")["delivery_status"]
    if not delivery_status.reindex(expected_status.index).eq(expected_status).all():
        raise ValueError("Delivery and order statuses must match.")
    return {name: len(frame) for name, frame in tables.items()}


def missing_value_report(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Return missing cell counts and percentages by table and column."""
    rows = []
    for table, frame in tables.items():
        for column in frame.columns:
            count = int(frame[column].isna().sum())
            rows.append({
                "table": table,
                "column": column,
                "missing_count": count,
                "missing_percent": round(count / max(len(frame), 1) * 100, 2),
            })
    return pd.DataFrame(rows)


def outlier_report(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Count IQR outliers without deleting legitimate high-value observations."""
    rows = []
    for column in columns:
        values = frame[column].dropna()
        if values.empty:
            rows.append({"column": column, "outlier_count": 0, "lower_bound": None, "upper_bound": None})
            continue
        q1, q3 = values.quantile([0.25, 0.75])
        spread = q3 - q1
        lower, upper = q1 - 1.5 * spread, q3 + 1.5 * spread
        rows.append({
            "column": column,
            "outlier_count": int(((values < lower) | (values > upper)).sum()),
            "lower_bound": round(float(lower), 2),
            "upper_bound": round(float(upper), 2),
        })
    return pd.DataFrame(rows)
