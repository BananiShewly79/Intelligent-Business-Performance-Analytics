-- Star Schema for Intelligent Business Performance & Profitability Analytics Platform
-- Target RDBMS: SQLite 3 (compatible with PostgreSQL with minimal type adjustments)

PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS vw_sales_analytics;
DROP TABLE IF EXISTS customer_rfm;
DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_dates;
DROP TABLE IF EXISTS dim_geography;
DROP TABLE IF EXISTS dim_products;
DROP TABLE IF EXISTS dim_customers;

CREATE TABLE dim_customers (
    customer_id TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    segment TEXT NOT NULL
);

CREATE TABLE dim_products (
    product_key INTEGER PRIMARY KEY,
    product_id TEXT NOT NULL,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    sub_category TEXT NOT NULL,
    UNIQUE (product_id, product_name)
);

CREATE TABLE dim_geography (
    geo_key INTEGER PRIMARY KEY,
    city TEXT NOT NULL,
    state TEXT NOT NULL,
    country TEXT NOT NULL,
    postal_code TEXT,
    market TEXT NOT NULL,
    region TEXT NOT NULL,
    market_region TEXT NOT NULL
);

CREATE TABLE dim_dates (
    date_key INTEGER PRIMARY KEY,
    full_date TEXT NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    year_quarter TEXT NOT NULL,
    month INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    year_month TEXT NOT NULL,
    day_of_week TEXT NOT NULL
);

CREATE TABLE fact_sales (
    row_id INTEGER PRIMARY KEY,
    order_id TEXT NOT NULL,
    customer_order_key TEXT NOT NULL,
    order_date_key INTEGER NOT NULL REFERENCES dim_dates(date_key),
    ship_date_key INTEGER NOT NULL REFERENCES dim_dates(date_key),
    order_date TEXT NOT NULL,
    ship_date TEXT NOT NULL,
    shipping_days INTEGER NOT NULL,
    ship_mode TEXT NOT NULL,
    order_priority TEXT NOT NULL,
    customer_id TEXT NOT NULL REFERENCES dim_customers(customer_id),
    product_key INTEGER NOT NULL REFERENCES dim_products(product_key),
    geo_key INTEGER NOT NULL REFERENCES dim_geography(geo_key),
    sales REAL NOT NULL,
    quantity INTEGER NOT NULL,
    discount REAL NOT NULL,
    discount_band TEXT NOT NULL,
    profit REAL NOT NULL,
    profit_margin_pct REAL NOT NULL,
    shipping_cost REAL NOT NULL,
    is_loss INTEGER NOT NULL
);

CREATE TABLE customer_rfm (
    customer_id TEXT PRIMARY KEY REFERENCES dim_customers(customer_id),
    customer_name TEXT NOT NULL,
    segment TEXT NOT NULL,
    primary_market TEXT NOT NULL,
    primary_region TEXT NOT NULL,
    first_order_date TEXT NOT NULL,
    last_order_date TEXT NOT NULL,
    recency_days INTEGER NOT NULL,
    frequency_orders INTEGER NOT NULL,
    monetary_sales REAL NOT NULL,
    total_profit REAL NOT NULL,
    total_quantity INTEGER NOT NULL,
    avg_order_value REAL NOT NULL,
    profit_margin_pct REAL NOT NULL,
    r_score INTEGER NOT NULL,
    f_score INTEGER NOT NULL,
    m_score INTEGER NOT NULL,
    rfm_code TEXT NOT NULL,
    rfm_total_score INTEGER NOT NULL,
    rfm_segment TEXT NOT NULL
);

CREATE INDEX idx_fact_sales_order_id ON fact_sales(order_id);
CREATE INDEX idx_fact_sales_customer_id ON fact_sales(customer_id);
CREATE INDEX idx_fact_sales_product_key ON fact_sales(product_key);
CREATE INDEX idx_fact_sales_geo_key ON fact_sales(geo_key);
CREATE INDEX idx_fact_sales_order_date_key ON fact_sales(order_date_key);
CREATE INDEX idx_dim_products_category ON dim_products(category, sub_category);
CREATE INDEX idx_dim_geography_market_region ON dim_geography(market, region);

CREATE VIEW vw_sales_analytics AS
SELECT
    f.row_id,
    f.order_id,
    f.customer_order_key,
    f.order_date,
    f.ship_date,
    d.year AS order_year,
    d.quarter AS order_quarter,
    d.year_quarter AS order_year_quarter,
    d.month AS order_month,
    d.month_name AS order_month_name,
    d.year_month AS order_year_month,
    d.day_of_week AS order_day_of_week,
    f.shipping_days,
    f.ship_mode,
    f.order_priority,
    c.customer_id,
    c.customer_name,
    c.segment,
    g.city,
    g.state,
    g.country,
    g.postal_code,
    g.market,
    g.region,
    g.market_region,
    p.product_key,
    p.product_id,
    p.product_name,
    p.category,
    p.sub_category,
    f.sales,
    f.quantity,
    f.discount,
    f.discount_band,
    f.profit,
    f.profit_margin_pct,
    f.shipping_cost,
    f.is_loss
FROM fact_sales f
JOIN dim_customers c ON f.customer_id = c.customer_id
JOIN dim_products p ON f.product_key = p.product_key
JOIN dim_geography g ON f.geo_key = g.geo_key
JOIN dim_dates d ON f.order_date_key = d.date_key;
