-- Day 3: core KPIs, contribution tables, cancellation cuts, and the monthly
-- market table used for additive revenue-change decomposition.

DROP TABLE IF EXISTS mart_monthly_kpis;
CREATE TABLE mart_monthly_kpis AS
SELECT
    invoice_month,
    ROUND(SUM(revenue_gbp), 2) AS revenue_gbp,
    COUNT(*) AS order_count,
    ROUND(SUM(revenue_gbp) / COUNT(*), 2) AS average_order_value_gbp,
    COUNT(DISTINCT customer_id) AS active_customers,
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END) AS anonymous_orders,
    SUM(units) AS units
FROM mart_orders
GROUP BY invoice_month
ORDER BY invoice_month;

CREATE UNIQUE INDEX idx_mart_monthly_kpis_month
    ON mart_monthly_kpis (invoice_month);

DROP TABLE IF EXISTS mart_monthly_cancellations;
CREATE TABLE mart_monthly_cancellations AS
WITH invoice_flags AS (
    SELECT
        invoice_no,
        SUBSTR(MIN(invoice_date), 1, 7) AS invoice_month,
        MAX(is_cancelled) AS is_cancelled
    FROM vw_deduplicated_retail_lines
    GROUP BY invoice_no
),
cancelled_values AS (
    SELECT
        invoice_month,
        SUM(cancelled_value_gbp) AS cancelled_value_gbp
    FROM mart_cancelled_orders
    GROUP BY invoice_month
)
SELECT
    flags.invoice_month,
    COUNT(*) AS all_identifiable_orders,
    SUM(flags.is_cancelled) AS cancelled_orders,
    ROUND(
        1.0 * SUM(flags.is_cancelled) / NULLIF(COUNT(*), 0),
        6
    ) AS cancellation_rate,
    ROUND(COALESCE(values_by_month.cancelled_value_gbp, 0), 2)
        AS cancelled_value_gbp
FROM invoice_flags AS flags
LEFT JOIN cancelled_values AS values_by_month
    ON values_by_month.invoice_month = flags.invoice_month
GROUP BY flags.invoice_month
ORDER BY flags.invoice_month;

CREATE UNIQUE INDEX idx_mart_monthly_cancellations_month
    ON mart_monthly_cancellations (invoice_month);

DROP TABLE IF EXISTS mart_country_contribution;
CREATE TABLE mart_country_contribution AS
WITH country_metrics AS (
    SELECT
        country,
        CASE WHEN country = 'United Kingdom' THEN 'domestic' ELSE 'cross_border' END
            AS market_scope,
        ROUND(SUM(line_revenue_gbp), 2) AS revenue_gbp,
        COUNT(DISTINCT invoice_no) AS order_count,
        COUNT(DISTINCT customer_id) AS active_customers,
        SUM(quantity) AS units
    FROM vw_clean_sales_lines
    GROUP BY country
)
SELECT
    country,
    market_scope,
    revenue_gbp,
    order_count,
    active_customers,
    units,
    ROUND(revenue_gbp / SUM(revenue_gbp) OVER (), 6) AS revenue_share,
    RANK() OVER (ORDER BY revenue_gbp DESC) AS revenue_rank
FROM country_metrics
ORDER BY revenue_gbp DESC;

DROP TABLE IF EXISTS mart_product_contribution;
CREATE TABLE mart_product_contribution AS
WITH product_metrics AS (
    SELECT
        stock_code,
        MAX(description) AS description,
        CASE
            WHEN UPPER(stock_code) IN (
                'POST',
                'DOT',
                'M',
                'D',
                'C2',
                'BANK CHARGES',
                'AMAZONFEE',
                'CRUK',
                'S',
                'B',
                'PADS',
                'ADJUST',
                'ADJUST2',
                'TEST001',
                'TEST002'
            ) THEN 'non_merchandise'
            ELSE 'merchandise'
        END AS product_type,
        ROUND(SUM(line_revenue_gbp), 2) AS revenue_gbp,
        COUNT(DISTINCT invoice_no) AS order_count,
        COUNT(DISTINCT customer_id) AS active_customers,
        SUM(quantity) AS units
    FROM vw_clean_sales_lines
    GROUP BY stock_code
)
SELECT
    stock_code,
    description,
    product_type,
    revenue_gbp,
    order_count,
    active_customers,
    units,
    ROUND(revenue_gbp / SUM(revenue_gbp) OVER (), 6) AS revenue_share,
    RANK() OVER (ORDER BY revenue_gbp DESC) AS revenue_rank
FROM product_metrics
ORDER BY revenue_gbp DESC;

DROP TABLE IF EXISTS mart_customer_contribution;
CREATE TABLE mart_customer_contribution AS
WITH customer_metrics AS (
    SELECT
        customer_id,
        MIN(country) AS primary_country,
        COUNT(DISTINCT country) AS country_count,
        ROUND(SUM(revenue_gbp), 2) AS revenue_gbp,
        COUNT(*) AS order_count,
        ROUND(AVG(revenue_gbp), 2) AS average_order_value_gbp,
        SUM(units) AS units,
        MIN(invoice_date) AS first_order_at,
        MAX(invoice_date) AS last_order_at
    FROM mart_orders
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    customer_id,
    primary_country,
    country_count,
    revenue_gbp,
    order_count,
    average_order_value_gbp,
    units,
    first_order_at,
    last_order_at,
    ROUND(revenue_gbp / SUM(revenue_gbp) OVER (), 6) AS identified_revenue_share,
    RANK() OVER (ORDER BY revenue_gbp DESC) AS revenue_rank
FROM customer_metrics
ORDER BY revenue_gbp DESC;

DROP TABLE IF EXISTS mart_monthly_country_revenue;
CREATE TABLE mart_monthly_country_revenue AS
SELECT
    invoice_month,
    country,
    ROUND(SUM(line_revenue_gbp), 2) AS revenue_gbp,
    COUNT(DISTINCT invoice_no) AS order_count,
    COUNT(DISTINCT customer_id) AS active_customers
FROM vw_clean_sales_lines
GROUP BY invoice_month, country;

CREATE UNIQUE INDEX idx_monthly_country_revenue_grain
    ON mart_monthly_country_revenue (invoice_month, country);

DROP TABLE IF EXISTS mart_cancellation_by_country;
CREATE TABLE mart_cancellation_by_country AS
WITH all_orders AS (
    SELECT
        invoice_no,
        MIN(country) AS country,
        MAX(is_cancelled) AS is_cancelled
    FROM vw_deduplicated_retail_lines
    GROUP BY invoice_no
)
SELECT
    country,
    COUNT(*) AS all_identifiable_orders,
    SUM(is_cancelled) AS cancelled_orders,
    ROUND(1.0 * SUM(is_cancelled) / NULLIF(COUNT(*), 0), 6)
        AS cancellation_rate
FROM all_orders
GROUP BY country
ORDER BY cancelled_orders DESC;

DROP TABLE IF EXISTS mart_cancellation_by_product;
CREATE TABLE mart_cancellation_by_product AS
SELECT
    stock_code,
    MAX(COALESCE(description, 'UNKNOWN DESCRIPTION')) AS description,
    COUNT(DISTINCT invoice_no) AS cancelled_orders,
    SUM(ABS(quantity)) AS cancelled_units,
    ROUND(SUM(ABS(signed_line_amount_gbp)), 2) AS cancelled_value_gbp
FROM vw_deduplicated_retail_lines
WHERE is_cancelled = 1
GROUP BY stock_code
ORDER BY cancelled_orders DESC;

DROP TABLE IF EXISTS mart_cancellation_by_customer;
CREATE TABLE mart_cancellation_by_customer AS
SELECT
    customer_id,
    MIN(country) AS primary_country,
    COUNT(DISTINCT invoice_no) AS cancelled_orders,
    SUM(ABS(quantity)) AS cancelled_units,
    ROUND(SUM(ABS(signed_line_amount_gbp)), 2) AS cancelled_value_gbp
FROM vw_deduplicated_retail_lines
WHERE is_cancelled = 1
  AND customer_id IS NOT NULL
GROUP BY customer_id
ORDER BY cancelled_orders DESC;

