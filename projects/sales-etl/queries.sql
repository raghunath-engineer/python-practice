-- SQL exploration of the loaded SQLite database.
-- All currency is stored in integer paise, then displayed in INR.

-- 1. Revenue by city
SELECT city, COUNT(*) AS orders, SUM(quantity) AS units,
       ROUND(SUM(quantity * unit_price_paise) / 100.0, 2) AS revenue_inr
FROM sales_orders
GROUP BY city
ORDER BY revenue_inr DESC;

-- 2. Top products by quantity sold
SELECT product, SUM(quantity) AS units,
       ROUND(SUM(quantity * unit_price_paise) / 100.0, 2) AS revenue_inr
FROM sales_orders
GROUP BY product
ORDER BY units DESC, product;

-- 3. Daily revenue trend
SELECT order_date, COUNT(*) AS orders,
       ROUND(SUM(quantity * unit_price_paise) / 100.0, 2) AS revenue_inr
FROM sales_orders
GROUP BY order_date
ORDER BY order_date;

-- 4. Quality check: should return zero rows
SELECT order_id, COUNT(*) AS occurrences
FROM sales_orders
GROUP BY order_id
HAVING COUNT(*) > 1;
