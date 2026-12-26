PRAGMA foreign_keys=ON;
CREATE TABLE dim_store(store_id INTEGER PRIMARY KEY, store TEXT NOT NULL UNIQUE, region TEXT NOT NULL);
CREATE TABLE dim_product(sku_id INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE, category TEXT NOT NULL, price_cents INTEGER NOT NULL CHECK(price_cents>0), cost_cents INTEGER NOT NULL CHECK(cost_cents>=0 AND cost_cents<=price_cents), lead_days INTEGER NOT NULL CHECK(lead_days>0), moq INTEGER NOT NULL CHECK(moq>0));
CREATE TABLE dim_date(date_key INTEGER PRIMARY KEY, date TEXT UNIQUE NOT NULL, month TEXT NOT NULL, quarter TEXT NOT NULL);
CREATE TABLE fact_sales(
 date_key INTEGER NOT NULL REFERENCES dim_date, store_id INTEGER NOT NULL REFERENCES dim_store, sku_id INTEGER NOT NULL REFERENCES dim_product,
 opening_units INTEGER NOT NULL CHECK(opening_units>=0), received_units INTEGER NOT NULL CHECK(received_units>=0),
 requested_units INTEGER NOT NULL CHECK(requested_units>=0), sold_units INTEGER NOT NULL CHECK(sold_units>=0 AND sold_units<=requested_units),
 lost_units INTEGER NOT NULL CHECK(lost_units=requested_units-sold_units), closing_units INTEGER NOT NULL CHECK(closing_units=opening_units+received_units-sold_units AND closing_units>=0),
 on_order_units INTEGER NOT NULL CHECK(on_order_units>=0), revenue_cents INTEGER NOT NULL CHECK(revenue_cents>=0), gross_profit_cents INTEGER NOT NULL,
 stockout_day INTEGER NOT NULL CHECK(stockout_day IN (0,1) AND stockout_day=(lost_units>0)),
 PRIMARY KEY(date_key,store_id,sku_id));
CREATE INDEX ix_store_sku_date ON fact_sales(store_id,sku_id,date_key);
CREATE INDEX ix_product_date ON fact_sales(sku_id,date_key);
