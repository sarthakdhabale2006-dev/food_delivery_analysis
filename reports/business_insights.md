# Business Insights

> **Synthetic sample data:** These figures describe the reproducible generated dataset, not a real delivery business. Re-run `python -m src.data_analysis` after regenerating data to refresh this report.

## Executive summary

- **10,000 orders** across **820 customers** and **50 restaurants**.
- **INR 3,607,539 delivered-order revenue**; cancelled orders are excluded. Average delivered order value is **INR 388**.
- Average completed delivery time is **37.5 minutes**; **12.2%** of all orders have delayed status.
- Cancellation rate is **7.0%**. Average submitted review rating is **3.98/5**.

## Findings to investigate

1. **Demand mix:** North Indian is the most frequently ordered category. Compare its sales and margin before expanding the menu.
2. **Restaurant performance:** Idli Express - Pune leads by delivered-order revenue in this sample. Compare the result with order volume and customer ratings before using it as a partner ranking.
3. **Customer retention:** 89.3% of active customers in this sample placed more than one order. Use this as a baseline for retention experiments, not as a real-world benchmark.
4. **Delivery operations:** Review delayed orders by city, restaurant, and time period to locate operational bottlenecks; cancellations and missing delivery-time values are excluded from the delivery-time average.
5. **Geography:** Delhi has the largest delivered-order sales in this sample. Check this alongside city-level restaurant coverage and order count.

## Data quality and scope

- Data is generated with seed `2025`; it covers order dates from 2025-01-01 through 2025-12-31.
- All order, delivery, restaurant, customer, and review links were validated. Row counts: customers 1,000, restaurants 50, orders 10,000, delivery 10,000, reviews 5,772.
- Delivery durations are blank for cancelled orders; review records are a sample of completed orders.
- No causal claims should be inferred from these simulated results.

## Charts

See the PNG files in `charts/` or open the interactive dashboard from `frontend/index.html`.
