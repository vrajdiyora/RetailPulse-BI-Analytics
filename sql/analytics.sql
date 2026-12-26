-- 1. Executive metrics: rates must be calculated from sums, not averages of row rates.
SELECT SUM(revenue_cents)/100.0 AS revenue, SUM(gross_profit_cents)/100.0 AS gross_profit,
 ROUND(100.0*SUM(gross_profit_cents)/NULLIF(SUM(revenue_cents),0),2) AS gross_margin_pct,
 ROUND(100.0*SUM(sold_units)/NULLIF(SUM(requested_units),0),2) AS fill_rate_pct,
 ROUND(100.0*SUM(stockout_day)/COUNT(*),2) AS stockout_day_pct
FROM fact_sales;
-- 2. Month over month trend (window function).
WITH monthly AS (SELECT d.month, SUM(f.revenue_cents)/100.0 revenue FROM fact_sales f JOIN dim_date d USING(date_key) GROUP BY d.month),
lagged AS (SELECT *, LAG(revenue) OVER (ORDER BY month) prior_month FROM monthly)
SELECT *, ROUND(100.0*(revenue-prior_month)/NULLIF(prior_month,0),2) mom_pct FROM lagged;
-- 3. Product ranking within category.
WITH totals AS (SELECT p.category,p.sku,SUM(f.revenue_cents)/100.0 revenue FROM fact_sales f JOIN dim_product p USING(sku_id) GROUP BY p.category,p.sku)
SELECT *, DENSE_RANK() OVER(PARTITION BY category ORDER BY revenue DESC) category_rank FROM totals;
-- 4. Store service performance.
SELECT s.store,SUM(f.lost_units) lost_units, ROUND(100.0*SUM(f.sold_units)/NULLIF(SUM(f.requested_units),0),2) fill_rate_pct
FROM fact_sales f JOIN dim_store s USING(store_id) GROUP BY s.store ORDER BY fill_rate_pct;
-- 5. Closing inventory is point-in-time; never sum it across calendar days.
SELECT s.store,p.category,SUM(f.closing_units) closing_units,SUM(f.on_order_units) on_order_units
FROM fact_sales f JOIN dim_store s USING(store_id) JOIN dim_product p USING(sku_id)
WHERE f.date_key=(SELECT MAX(date_key) FROM fact_sales) GROUP BY s.store,p.category;
-- 6. Data quality: daily balance/continuity must return zero rows.
WITH balances AS (SELECT *,LAG(closing_units) OVER(PARTITION BY store_id,sku_id ORDER BY date_key) prior_close FROM fact_sales)
SELECT date_key,store_id,sku_id FROM balances WHERE opening_units<>prior_close OR closing_units<>opening_units+received_units-sold_units;
