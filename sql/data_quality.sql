-- Data Quality & Integrity Validation Queries
-- Database: data/processed/superstore_analytics.db

-- 1. Table row counts across the Star Schema
SELECT 'fact_sales' AS table_name, COUNT(*) AS row_count FROM fact_sales
UNION ALL
SELECT 'dim_customers', COUNT(*) FROM dim_customers
UNION ALL
SELECT 'dim_products', COUNT(*) FROM dim_products
UNION ALL
SELECT 'dim_geography', COUNT(*) FROM dim_geography
UNION ALL
SELECT 'dim_dates', COUNT(*) FROM dim_dates
UNION ALL
SELECT 'customer_rfm', COUNT(*) FROM customer_rfm;

-- 2. Null & range checks on core fact measures
SELECT
    SUM(CASE WHEN order_id IS NULL OR TRIM(order_id) = '' THEN 1 ELSE 0 END) AS missing_order_id,
    SUM(CASE WHEN customer_id IS NULL OR TRIM(customer_id) = '' THEN 1 ELSE 0 END) AS missing_customer_id,
    SUM(CASE WHEN sales <= 0 THEN 1 ELSE 0 END) AS non_positive_sales,
    SUM(CASE WHEN quantity <= 0 THEN 1 ELSE 0 END) AS non_positive_quantity,
    SUM(CASE WHEN discount < 0 OR discount > 1 THEN 1 ELSE 0 END) AS invalid_discount,
    SUM(CASE WHEN shipping_cost < 0 THEN 1 ELSE 0 END) AS negative_shipping_cost,
    SUM(CASE WHEN shipping_days < 0 THEN 1 ELSE 0 END) AS ship_before_order_count
FROM fact_sales;

-- 3. Referential integrity check (orphan foreign keys)
SELECT
    (SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_customers c ON f.customer_id = c.customer_id WHERE c.customer_id IS NULL) AS orphan_customers,
    (SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_products p ON f.product_key = p.product_key WHERE p.product_key IS NULL) AS orphan_products,
    (SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_geography g ON f.geo_key = g.geo_key WHERE g.geo_key IS NULL) AS orphan_geography,
    (SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_dates d ON f.order_date_key = d.date_key WHERE d.date_key IS NULL) AS orphan_order_dates;

-- 4. Postal code completeness split: US vs International
SELECT
    CASE WHEN g.country = 'United States' THEN 'United States' ELSE 'International' END AS geo_scope,
    COUNT(*) AS line_items,
    SUM(CASE WHEN g.postal_code IS NULL THEN 1 ELSE 0 END) AS missing_postal_codes,
    SUM(CASE WHEN g.postal_code IS NOT NULL THEN 1 ELSE 0 END) AS populated_postal_codes
FROM fact_sales f
JOIN dim_geography g ON f.geo_key = g.geo_key
GROUP BY geo_scope;

-- 5. Loss-making and zero-profit transaction audit (valid commercial events, retained)
SELECT
    CASE
        WHEN profit > 0 THEN 'Profitable'
        WHEN profit < 0 THEN 'Loss-making'
        ELSE 'Break-even'
    END AS profitability_status,
    COUNT(*) AS line_items,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(AVG(discount) * 100.0, 2) AS avg_discount_pct
FROM fact_sales
GROUP BY profitability_status
ORDER BY line_items DESC;
