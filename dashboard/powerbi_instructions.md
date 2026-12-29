# Power BI Dashboard Setup

## 1. Import the sample data

In Power BI Desktop, choose **Get data → Text/CSV** and import the five files in `dataset/`. Confirm that `order_date`, `signup_date`, `delivery_date`, and `review_date` are typed as dates/datetimes; amounts and minutes should be numeric. The CSVs contain reproducible **synthetic sample data**.

## 2. Model relationships

Create these one-to-many relationships, with single-direction filtering from the dimension table:

| One side | Many side | Cardinality |
| --- | --- | --- |
| `customers[customer_id]` | `orders[customer_id]` | 1:* |
| `restaurants[restaurant_id]` | `orders[restaurant_id]` | 1:* |
| `orders[order_id]` | `delivery[order_id]` | 1:1 |
| `orders[order_id]` | `reviews[order_id]` | 1:0..1 |

Use `restaurants[city]` for restaurant/city sales. In this dataset, each order's restaurant is in the customer's city. For a production model, add a dedicated Date table and mark it as the date table.

## 3. Create DAX measures

Create these measures in the `orders` table. `Delayed` means the order was successfully completed late, so it counts as revenue; cancelled orders do not.

```DAX
Total Orders =
    DISTINCTCOUNT ( orders[order_id] )
```
Counts unique placed orders, regardless of outcome.

```DAX
Completed Orders =
    CALCULATE (
        [Total Orders],
        orders[order_status] IN { "Delivered", "Delayed" }
    )
```
Counts successfully delivered orders, including delayed deliveries.

```DAX
Total Revenue =
    CALCULATE (
        SUM ( orders[order_amount] ),
        orders[order_status] IN { "Delivered", "Delayed" }
    )
```
Sums completed order amounts in INR and excludes cancelled orders.

```DAX
Average Order Value =
    DIVIDE ( [Total Revenue], [Completed Orders], 0 )
```
Revenue per completed order.

```DAX
Average Delivery Time =
    AVERAGE ( delivery[delivery_time_minutes] )
```
Average observed delivery duration; cancelled deliveries have a blank duration and are ignored.

```DAX
Cancellation Rate =
    DIVIDE (
        CALCULATE ( [Total Orders], orders[order_status] = "Cancelled" ),
        [Total Orders],
        0
    )
```
Share of placed orders that were cancelled. Format as Percentage.

```DAX
Average Customer Rating =
    AVERAGE ( reviews[rating] )
```
Average submitted review rating on the 1–5 scale.

```DAX
Delayed Orders =
    CALCULATE ( [Total Orders], orders[order_status] = "Delayed" )
```
Counts completed deliveries marked late. Optional delayed-rate measure:

```DAX
Delayed Rate =
    DIVIDE ( [Delayed Orders], [Total Orders], 0 )
```

## 4. Lay out the report

- **Theme:** white canvas `#F7F8FA`, dark navy `#142A43`, orange accent `#F47B20`; use navy headings and orange highlights.
- **KPI cards:** Total Orders, Total Revenue, Average Order Value, Average Delivery Time, Cancellation Rate, Average Customer Rating.
- **Visuals:** line chart (month from `orders[order_date]` vs Total Revenue); horizontal bar (food category vs Total Orders); horizontal bar (restaurant vs Total Revenue, visual Top N filter 10); Map (restaurant city/location vs Total Revenue); donut (payment method vs Total Orders); column chart (delivery status or delivery-time bins vs order count); bar chart (review rating vs review count).
- **Slicers:** `orders[order_date]` (Between), `restaurants[city]`, restaurant name, food category, and order status. Sync slicers across pages if using multiple pages.
- **Formatting:** show revenue and order value as INR currency; delivery duration as minutes; ratings with a 0–5 axis. Add tooltip fields for order volume and average rating.

For a city map, categorize `restaurants[city]` as **City** in Column tools. If Power BI cannot geocode a city unambiguously, use a filled map or a sorted city-sales bar chart as an accessible alternative.

## 5. Refresh

Use **Transform data → Data source settings** to point to this project's `dataset/` folder. After regenerating the data, use **Refresh**. `src/data_analysis.py` also exports the same data into `frontend/data/dashboard_data.json` for the HTML dashboard.
