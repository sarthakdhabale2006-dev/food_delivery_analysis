"""Generate reproducible, clearly labeled synthetic food-delivery data."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = PROJECT_ROOT / "dataset"
RANDOM_SEED = 2025

CITIES = [
    "Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai",
    "Pune", "Kolkata", "Jaipur", "Ahmedabad", "Kochi",
]
CITY_WEIGHTS = [0.18, 0.15, 0.14, 0.12, 0.10, 0.09, 0.07, 0.06, 0.05, 0.04]
CATEGORIES = [
    "North Indian", "South Indian", "Chinese", "Biryani", "Fast Food",
    "Desserts", "Street Food", "Healthy",
]
RESTAURANT_NAMES = [
    "Spice Route", "Dosa District", "Curry Leaf Kitchen", "The Biryani House",
    "Tandoori Tales", "Wok & Roll", "Chaat Junction", "Saffron Table",
    "Masala Mill", "Coastal Curry Co.", "Green Bowl", "Sweet Truth",
    "Punjab Grill House", "Idli Express", "Urban Tadka", "Namma Oota",
    "The Kebab Studio", "Bombay Frankie Co.", "Chennai Meals", "Royal Rasoi",
    "Hakka Nation", "Bengal Bites", "Jaipur Thali Co.", "Malabar Spice",
    "The Healthy Plate",
]
PAYMENT_METHODS = ["UPI", "Credit Card", "Debit Card", "Cash on Delivery", "Wallet"]
PAYMENT_WEIGHTS = [0.46, 0.20, 0.13, 0.14, 0.07]
FOOD_CATEGORIES = np.array(CATEGORIES)
CATEGORY_WEIGHTS = [0.19, 0.17, 0.14, 0.16, 0.13, 0.08, 0.08, 0.05]


def _sample_names(rng: np.random.Generator, count: int) -> list[str]:
    first_names = np.array([
        "Aarav", "Aditi", "Aditya", "Ananya", "Arjun", "Diya", "Ishaan",
        "Kavya", "Meera", "Neha", "Priya", "Rahul", "Rohan", "Saanvi",
        "Sanjay", "Shreya", "Vikram", "Zoya", "Dev", "Maya",
    ])
    last_names = np.array([
        "Sharma", "Patel", "Reddy", "Nair", "Iyer", "Khan", "Singh",
        "Das", "Joshi", "Rao", "Mehta", "Kapoor", "Pillai", "Kulkarni",
    ])
    return [
        f"{rng.choice(first_names)} {rng.choice(last_names)}"
        for _ in range(count)
    ]


def _make_customers(rng: np.random.Generator, count: int) -> pd.DataFrame:
    signup_start = np.datetime64("2023-01-01")
    signup_end = np.datetime64("2025-01-01")
    signup_days = rng.integers(0, int((signup_end - signup_start) / np.timedelta64(1, "D")), count)
    return pd.DataFrame({
        "customer_id": [f"C{i:05d}" for i in range(1, count + 1)],
        "customer_name": _sample_names(rng, count),
        "age": rng.integers(18, 66, count),
        "gender": rng.choice(["Female", "Male", "Non-binary", "Prefer not to say"], count,
                            p=[0.47, 0.49, 0.01, 0.03]),
        "city": rng.choice(CITIES, count, p=CITY_WEIGHTS),
        "signup_date": pd.to_datetime(signup_start + signup_days.astype("timedelta64[D]")),
        "customer_segment": rng.choice(["Regular", "Occasional", "New"], count,
                                    p=[0.35, 0.45, 0.20]),
    })


def _make_restaurants(rng: np.random.Generator, count: int) -> pd.DataFrame:
    if count >= len(CITIES):
        extra_cities = rng.choice(CITIES, count - len(CITIES), p=CITY_WEIGHTS)
        cities = np.concatenate([np.asarray(CITIES), extra_cities])
        rng.shuffle(cities)
    else:
        cities = rng.choice(CITIES, count, p=CITY_WEIGHTS)
    names = [RESTAURANT_NAMES[i % len(RESTAURANT_NAMES)] for i in range(count)]
    return pd.DataFrame({
        "restaurant_id": [f"R{i:03d}" for i in range(1, count + 1)],
        "restaurant_name": [f"{name} - {city}" for name, city in zip(names, cities)],
        "city": cities,
        "cuisine_type": rng.choice(CATEGORIES, count, p=CATEGORY_WEIGHTS),
        "average_rating": np.round(rng.uniform(3.2, 4.9, count), 1),
        "price_range": rng.choice(["Budget", "Mid-range", "Premium"], count,
                                  p=[0.35, 0.50, 0.15]),
    })


def generate_datasets(
    output_dir: Path = DATASET_DIR,
    customer_count: int = 1_000,
    restaurant_count: int = 50,
    order_count: int = 10_000,
    seed: int = RANDOM_SEED,
) -> dict[str, pd.DataFrame]:
    """Create the five related CSV tables using a deterministic random seed."""
    if min(customer_count, restaurant_count, order_count) <= 0:
        raise ValueError("Customer, restaurant, and order counts must be positive.")

    rng = np.random.default_rng(seed)
    output_dir.mkdir(parents=True, exist_ok=True)
    customers = _make_customers(rng, customer_count)
    restaurants = _make_restaurants(rng, restaurant_count)

    segment_concentration = customers["customer_segment"].map({
        "Regular": 1.2,
        "Occasional": 0.7,
        "New": 0.35,
    }).to_numpy()
    customer_weights = rng.gamma(shape=segment_concentration, scale=1.0)
    customer_weights /= customer_weights.sum()
    customer_indices = rng.choice(customer_count, order_count, p=customer_weights)
    customer_cities = customers.iloc[customer_indices]["city"].to_numpy()
    city_to_restaurants = {
        city: np.flatnonzero(restaurants["city"].to_numpy() == city)
        for city in CITIES
    }
    restaurant_indices = np.array([
        rng.choice(city_to_restaurants[city]) if len(city_to_restaurants[city])
        else rng.integers(0, restaurant_count)
        for city in customer_cities
    ])

    start = np.datetime64("2025-01-01")
    day_offsets = rng.integers(0, 365, order_count)
    minute_offsets = rng.integers(0, 24 * 60, order_count)
    order_dates = (start + day_offsets.astype("timedelta64[D]")
                   + minute_offsets.astype("timedelta64[m]"))
    categories = rng.choice(FOOD_CATEGORIES, order_count, p=CATEGORY_WEIGHTS)
    quantity = rng.choice([1, 2, 3, 4], order_count, p=[0.69, 0.23, 0.065, 0.015])
    unit_prices = rng.choice([140, 180, 220, 260, 320, 400, 520], order_count,
                             p=[0.12, 0.20, 0.23, 0.20, 0.14, 0.08, 0.03])
    status = rng.choice(["Delivered", "Delayed", "Cancelled"], order_count,
                        p=[0.81, 0.12, 0.07])

    orders = pd.DataFrame({
        "order_id": [f"O{i:06d}" for i in range(1, order_count + 1)],
        "customer_id": customers.iloc[customer_indices]["customer_id"].to_numpy(),
        "restaurant_id": restaurants.iloc[restaurant_indices]["restaurant_id"].to_numpy(),
        "order_date": pd.to_datetime(order_dates),
        "food_category": categories,
        "quantity": quantity,
        "order_amount": np.round(unit_prices * quantity + rng.integers(0, 81, order_count), 2),
        "payment_method": rng.choice(PAYMENT_METHODS, order_count, p=PAYMENT_WEIGHTS),
        "order_status": status,
    })

    delivered_mask = status != "Cancelled"
    delivery_minutes = np.full(order_count, np.nan)
    delivery_minutes[delivered_mask] = np.clip(
        rng.normal(34, 9, delivered_mask.sum()), 12, 90
    ).round().astype(int)
    delayed_indices = np.flatnonzero(status == "Delayed")
    delivery_minutes[delayed_indices] = rng.integers(46, 76, len(delayed_indices))
    delivery = pd.DataFrame({
        "delivery_id": [f"D{i:06d}" for i in range(1, order_count + 1)],
        "order_id": orders["order_id"],
        "delivery_distance_km": np.round(rng.gamma(2.1, 2.0, order_count).clip(0.5, 25), 1),
        "delivery_time_minutes": delivery_minutes,
        "delivery_status": status,
        "delivery_date": orders["order_date"] + pd.to_timedelta(
            np.nan_to_num(delivery_minutes, nan=0), unit="m"
        ),
    })

    reviewable_indices = np.flatnonzero(delivered_mask)
    review_indices = reviewable_indices[
        rng.random(len(reviewable_indices)) < 0.62
    ]
    ratings = rng.choice([1, 2, 3, 4, 5], len(review_indices),
                         p=[0.04, 0.07, 0.15, 0.36, 0.38])
    review_dates = orders.iloc[review_indices]["order_date"] + pd.to_timedelta(
        rng.integers(0, 4, len(review_indices)), unit="D"
    )
    reviews = pd.DataFrame({
        "review_id": [f"V{i:06d}" for i in range(1, len(review_indices) + 1)],
        "order_id": orders.iloc[review_indices]["order_id"].to_numpy(),
        "customer_id": orders.iloc[review_indices]["customer_id"].to_numpy(),
        "rating": ratings,
        "review_text": [
            rng.choice([
                "Fresh food and friendly service.",
                "Good value and delivered as expected.",
                "Tasty meal; delivery took longer than planned.",
                "Order was well packed and arrived hot.",
                "Could improve packaging and delivery updates.",
                "Enjoyed the meal and would order again.",
            ])
            for _ in review_indices
        ],
        "review_date": pd.to_datetime(review_dates),
    })

    datasets = {
        "customers": customers,
        "restaurants": restaurants,
        "orders": orders,
        "delivery": delivery,
        "reviews": reviews,
    }
    for name, frame in datasets.items():
        frame.to_csv(output_dir / f"{name}.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
    return datasets


def main() -> None:
    datasets = generate_datasets()
    print("Synthetic sample datasets generated:")
    for name, frame in datasets.items():
        print(f"  {name}.csv: {len(frame):,} rows")


if __name__ == "__main__":
    main()
