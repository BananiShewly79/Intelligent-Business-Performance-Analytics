-- Executive Sales, Product, Regional & Discount Profitability SQL Queries
-- Database: data/processed/superstore_analytics.db

-- 1. Executive Headline KPIs (reconciles directly with Python & Power BI)
SELECT
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_order_key) AS total_customer_orders,
    SUM(quantity) AS total_quantity,
    ROUND(SUM(sales) * 1.0 / COUNT(DISTINCT order_id), 2) AS avg_order_value,
    ROUND(SUM(profit) * 100.0 / SUM(sales), 2) AS profit_margin_pct,
    ROUND(AVG(discount) * 100.0, 2) AS avg_discount_pct,
    SUM(is_loss) AS loss_making_line_items
FROM fact_sales;

-- 2. Yearly Sales, Profit & YoY Growth
WITH yearly AS (
    SELECT
        order_year,
        ROUND(SUM(sales), 2) AS total_sales,
        ROUND(SUM(profit), 2) AS total_profit,
        COUNT(DISTINCT order_id) AS total_orders,
        SUM(quantity) AS total_quantity
    FROM vw_sales_analytics
    GROUP BY order_year
)
SELECT
    order_year,
    total_sales,
    total_profit,
    ROUND(total_profit * 100.0 / total_sales, 2) AS profit_margin_pct,
    total_orders,
    total_quantity,
    ROUND(
        (total_sales - LAG(total_sales) OVER (ORDER BY order_year)) * 100.0
        / NULLIF(LAG(total_sales) OVER (ORDER BY order_year), 0),
        2
    ) AS yoy_sales_growth_pct
FROM yearly
ORDER BY order_year;

-- 3. Monthly Sales & Profit Trend
SELECT
    order_year_month,
    ROUND(SUM(sales), 2) AS monthly_sales,
    ROUND(SUM(profit), 2) AS monthly_profit,
    ROUND(SUM(profit) * 100.0 / SUM(sales), 2) AS profit_margin_pct,
    COUNT(DISTINCT order_id) AS monthly_orders
FROM vw_sales_analytics
GROUP BY order_year_month
ORDER BY order_year_month;

-- 4. Sales & Profitability by Product Category
SELECT
    category,
    COUNT(*) AS line_items,
    SUM(quantity) AS total_quantity,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) * 100.0 / SUM(sales), 2) AS profit_margin_pct,
    ROUND(AVG(discount) * 100.0, 2) AS avg_discount_pct,
    ROUND(SUM(is_loss) * 100.0 / COUNT(*), 2) AS loss_rate_pct
FROM vw_sales_analytics
GROUP BY category
ORDER BY total_sales DESC;

-- 5. Sub-Category Performance Ranking (Profitability & Discount Exposure)
SELECT
    category,
    sub_category,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) * 100.0 / SUM(sales), 2) AS profit_margin_pct,
    SUM(quantity) AS total_quantity,
    ROUND(AVG(discount) * 100.0, 2) AS avg_discount_pct,
    ROUND(SUM(is_loss) * 100.0 / COUNT(*), 2) AS loss_rate_pct
FROM vw_sales_analytics
GROUP BY category, sub_category
ORDER BY total_profit DESC;

-- 6. Top 10 Products by Profit
SELECT
    product_name,
    category,
    sub_category,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) * 100.0 / SUM(sales), 2) AS profit_margin_pct,
    SUM(quantity) AS total_quantity
FROM vw_sales_analytics
GROUP BY product_name, category, sub_category
ORDER BY total_profit DESC
LIMIT 10;

-- 7. Top 10 Loss-Making Products
SELECT
    product_name,
    category,
    sub_category,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) * 100.0 / SUM(sales), 2) AS profit_margin_pct,
    ROUND(AVG(discount) * 100.0, 2) AS avg_discount_pct,
    SUM(is_loss) AS loss_transactions
FROM vw_sales_analytics
GROUP BY product_name, category, sub_category
HAVING SUM(profit) < 0
ORDER BY total_profit ASC
LIMIT 10;

-- 8. Market & Region Performance Breakdown
SELECT
    market,
    region,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) * 100.0 / SUM(sales), 2) AS profit_margin_pct,
    ROUND(AVG(discount) * 100.0, 2) AS avg_discount_pct,
    ROUND(SUM(is_loss) * 100.0 / COUNT(*), 2) AS loss_rate_pct
FROM vw_sales_analytics
GROUP BY market, region
ORDER BY total_sales DESC;

-- 9. Top 15 Countries by Sales & Profitability
SELECT
    country,
    market,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) * 100.0 / SUM(sales), 2) AS profit_margin_pct,
    ROUND(AVG(discount) * 100.0, 2) AS avg_discount_pct
FROM vw_sales_analytics
GROUP BY country, market
ORDER BY total_sales DESC
LIMIT 15;

-- 10. Discount Band Impact on Margin & Loss Rate
SELECT
    discount_band,
    COUNT(*) AS line_items,
    SUM(quantity) AS total_quantity,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) * 100.0 / SUM(sales), 2) AS profit_margin_pct,
    ROUND(SUM(is_loss) * 100.0 / COUNT(*), 2) AS loss_rate_pct
FROM fact_sales
GROUP BY discount_band
ORDER BY CASE discount_band
    WHEN 'No Discount (0%)' THEN 1
    WHEN 'Low (1%-10%)' THEN 2
    WHEN 'Moderate (11%-20%)' THEN 3
    WHEN 'High (21%-40%)' THEN 4
    ELSE 5
END;
