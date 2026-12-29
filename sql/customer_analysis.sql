-- Customer Intelligence & RFM Segmentation SQL Queries
-- Database: data/processed/superstore_analytics.db

-- 1. Customer Count & Segment Summary
SELECT
    segment,
    COUNT(DISTINCT customer_id) AS unique_customer_ids,
    COUNT(DISTINCT customer_name) AS unique_customer_names,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) * 100.0 / SUM(sales), 2) AS profit_margin_pct,
    ROUND(SUM(sales) * 1.0 / COUNT(DISTINCT customer_id), 2) AS avg_revenue_per_customer
FROM vw_sales_analytics
GROUP BY segment
ORDER BY total_sales DESC;

-- 2. Top 10 Customers by Revenue & Profit Contribution
SELECT
    customer_id,
    customer_name,
    segment,
    primary_market,
    frequency_orders,
    ROUND(monetary_sales, 2) AS total_sales,
    ROUND(total_profit, 2) AS total_profit,
    ROUND(avg_order_value, 2) AS avg_order_value,
    rfm_segment
FROM customer_rfm
ORDER BY monetary_sales DESC
LIMIT 10;

-- 3. RFM Segment Distribution & Revenue Share
SELECT
    rfm_segment,
    COUNT(*) AS customer_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM customer_rfm), 2) AS customer_share_pct,
    ROUND(SUM(monetary_sales), 2) AS total_sales,
    ROUND(SUM(monetary_sales) * 100.0 / (SELECT SUM(monetary_sales) FROM customer_rfm), 2) AS revenue_share_pct,
    ROUND(SUM(total_profit), 2) AS total_profit,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(frequency_orders), 1) AS avg_orders,
    ROUND(AVG(monetary_sales), 2) AS avg_customer_spend
FROM customer_rfm
GROUP BY rfm_segment
ORDER BY total_sales DESC;

-- 4. Top 10% Customer Revenue Concentration (Pareto)
WITH ranked AS (
    SELECT
        customer_id,
        monetary_sales,
        ROW_NUMBER() OVER (ORDER BY monetary_sales DESC) AS rn,
        COUNT(*) OVER () AS total_customers,
        SUM(monetary_sales) OVER () AS grand_total_sales
    FROM customer_rfm
)
SELECT
    MAX(CASE WHEN rn <= CAST(ROUND(total_customers * 0.10) AS INTEGER) THEN rn END) AS top_10_pct_customer_count,
    ROUND(SUM(CASE WHEN rn <= CAST(ROUND(total_customers * 0.10) AS INTEGER) THEN monetary_sales ELSE 0 END), 2) AS top_10_pct_sales,
    ROUND(SUM(CASE WHEN rn <= CAST(ROUND(total_customers * 0.10) AS INTEGER) THEN monetary_sales ELSE 0 END) * 100.0 / MAX(grand_total_sales), 2) AS top_10_pct_revenue_share,
    ROUND(SUM(CASE WHEN rn <= CAST(ROUND(total_customers * 0.20) AS INTEGER) THEN monetary_sales ELSE 0 END) * 100.0 / MAX(grand_total_sales), 2) AS top_20_pct_revenue_share
FROM ranked;

-- 5. High-Value At-Risk Customers for Retention Outreach
SELECT
    customer_id,
    customer_name,
    segment,
    primary_market,
    primary_region,
    recency_days,
    frequency_orders,
    ROUND(monetary_sales, 2) AS total_sales,
    ROUND(total_profit, 2) AS total_profit,
    rfm_code
FROM customer_rfm
WHERE rfm_segment = 'At Risk'
ORDER BY monetary_sales DESC
LIMIT 20;
