USE food_delivery_analytics;

-- 1. Delivered revenue (delayed orders were completed and remain revenue).
SELECT ROUND(SUM(order_amount), 2) AS delivered_revenue_inr
FROM orders
WHERE order_status IN ('Delivered', 'Delayed');

-- 2. Monthly revenue trend.
SELECT DATE_FORMAT(order_date, '%Y-%m') AS sales_month,
       ROUND(SUM(order_amount), 2) AS revenue_inr,
       COUNT(*) AS completed_orders
FROM orders
WHERE order_status IN ('Delivered', 'Delayed')
GROUP BY DATE_FORMAT(order_date, '%Y-%m')
ORDER BY sales_month;

-- 3. Top 10 restaurants by completed-order revenue.
SELECT r.restaurant_name, r.city, ROUND(SUM(o.order_amount), 2) AS revenue_inr,
       COUNT(*) AS completed_orders
FROM orders o
JOIN restaurants r ON r.restaurant_id = o.restaurant_id
WHERE o.order_status IN ('Delivered', 'Delayed')
GROUP BY r.restaurant_id, r.restaurant_name, r.city
ORDER BY revenue_inr DESC
LIMIT 10;

-- 4. Most popular food categories.
SELECT food_category, COUNT(*) AS order_count,
       ROUND(SUM(order_amount), 2) AS completed_revenue_inr
FROM orders
WHERE order_status IN ('Delivered', 'Delayed')
GROUP BY food_category
ORDER BY order_count DESC;

-- 5. Repeat customers (at least two orders).
SELECT c.customer_id, c.customer_name, c.city, COUNT(*) AS order_count
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.customer_name, c.city
HAVING COUNT(*) >= 2
ORDER BY order_count DESC;

-- 6. Average delivery time; cancelled orders have no delivery duration.
SELECT ROUND(AVG(delivery_time_minutes), 1) AS average_delivery_minutes
FROM delivery
WHERE delivery_status IN ('Delivered', 'Delayed');

-- 7. Delayed orders and delay share.
SELECT COUNT(*) AS delayed_orders,
       ROUND(100.0 * SUM(order_status = 'Delayed') / COUNT(*), 2) AS delayed_percent
FROM orders;

-- 8. Cancellation rate.
SELECT COUNT(*) AS total_orders,
       SUM(order_status = 'Cancelled') AS cancelled_orders,
       ROUND(100.0 * SUM(order_status = 'Cancelled') / COUNT(*), 2) AS cancellation_percent
FROM orders;

-- 9. Customer satisfaction by restaurant.
SELECT r.restaurant_name, ROUND(AVG(rv.rating), 2) AS average_rating,
       COUNT(rv.review_id) AS review_count
FROM restaurants r
LEFT JOIN orders o ON o.restaurant_id = r.restaurant_id
LEFT JOIN reviews rv ON rv.order_id = o.order_id
GROUP BY r.restaurant_id, r.restaurant_name
HAVING COUNT(rv.review_id) > 0
ORDER BY average_rating DESC, review_count DESC;

-- 10. City-wise completed sales.
SELECT r.city, COUNT(*) AS completed_orders,
       ROUND(SUM(o.order_amount), 2) AS revenue_inr
FROM orders o
JOIN restaurants r ON r.restaurant_id = o.restaurant_id
WHERE o.order_status IN ('Delivered', 'Delayed')
GROUP BY r.city
ORDER BY revenue_inr DESC;
