-- Sales analytics queries (SQLite; also run on MySQL/PostgreSQL/SQL Server with small date-function changes)
-- Each query starts with a "-- name:" line so scripts/run_sql.py can save its result.

-- name: kpis
SELECT ROUND(SUM(sales_amount), 2)                      AS total_revenue,
       COUNT(DISTINCT order_id)                         AS total_orders,
       SUM(quantity)                                    AS units_sold,
       COUNT(DISTINCT customer_id)                      AS customers,
       ROUND(SUM(sales_amount) / COUNT(DISTINCT order_id), 2) AS avg_order_value
FROM fact_sales;

-- name: top_products
SELECT p.product, p.category, SUM(f.quantity) AS units, ROUND(SUM(f.sales_amount), 2) AS revenue,
       ROUND(100.0 * SUM(f.sales_amount) / (SELECT SUM(sales_amount) FROM fact_sales), 1) AS revenue_share_pct
FROM fact_sales f JOIN dim_product p USING (product_id)
GROUP BY p.product, p.category
ORDER BY revenue DESC;

-- name: monthly_trend
SELECT strftime('%Y-%m', order_date) AS year_month, ROUND(SUM(sales_amount), 2) AS revenue,
       COUNT(DISTINCT order_id) AS orders
FROM fact_sales GROUP BY year_month ORDER BY year_month;

-- name: yoy_by_month
SELECT CAST(strftime('%m', order_date) AS INTEGER) AS month_num,
       ROUND(SUM(CASE WHEN strftime('%Y', order_date) = '2025' THEN sales_amount END), 2) AS revenue_2025,
       ROUND(SUM(CASE WHEN strftime('%Y', order_date) = '2026' THEN sales_amount END), 2) AS revenue_2026
FROM fact_sales GROUP BY month_num ORDER BY month_num;

-- name: category_by_region
SELECT g.region, p.category, ROUND(SUM(f.sales_amount), 2) AS revenue
FROM fact_sales f JOIN dim_product p USING (product_id) JOIN dim_geo g USING (geo_id)
GROUP BY g.region, p.category ORDER BY g.region, revenue DESC;

-- name: top_cities
SELECT g.city, g.region, ROUND(SUM(f.sales_amount), 2) AS revenue, COUNT(DISTINCT f.order_id) AS orders
FROM fact_sales f JOIN dim_geo g USING (geo_id)
WHERE g.city <> 'Unknown'
GROUP BY g.city, g.region ORDER BY revenue DESC LIMIT 10;

-- name: channel_mix
SELECT channel, ROUND(SUM(sales_amount), 2) AS revenue, COUNT(DISTINCT order_id) AS orders,
       ROUND(AVG(discount_pct), 1) AS avg_discount_pct
FROM fact_sales GROUP BY channel ORDER BY revenue DESC;

-- name: discount_impact
SELECT discount_pct, COUNT(*) AS orders, ROUND(AVG(quantity), 2) AS avg_units, ROUND(AVG(sales_amount), 2) AS avg_order_value
FROM fact_sales GROUP BY discount_pct ORDER BY discount_pct;

-- name: repeat_customers
WITH c AS (SELECT customer_id, COUNT(DISTINCT order_id) AS n FROM fact_sales GROUP BY customer_id)
SELECT SUM(CASE WHEN n > 1 THEN 1 ELSE 0 END) AS repeat_customers, COUNT(*) AS customers,
       ROUND(100.0 * SUM(CASE WHEN n > 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS repeat_rate_pct
FROM c;
