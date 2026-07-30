-- Day 4: first purchase, monthly cohort retention, and repeat purchase.
-- Cohort retention excludes the final partial month (2011-12) from both
-- acquisition cohorts and observed activity windows.

DROP TABLE IF EXISTS mart_customer_month_activity;
CREATE TABLE mart_customer_month_activity AS
SELECT
    customer_id,
    invoice_month,
    COUNT(*) AS order_count,
    ROUND(SUM(revenue_gbp), 2) AS revenue_gbp
FROM mart_orders
WHERE customer_id IS NOT NULL
GROUP BY customer_id, invoice_month;

CREATE UNIQUE INDEX idx_customer_month_activity_grain
    ON mart_customer_month_activity (customer_id, invoice_month);

DROP TABLE IF EXISTS mart_customer_first_purchase;
CREATE TABLE mart_customer_first_purchase AS
WITH ranked_orders AS (
    SELECT
        customer_id,
        invoice_no,
        invoice_date,
        invoice_month,
        country,
        ROW_NUMBER() OVER (
            PARTITION BY customer_id
            ORDER BY invoice_date, invoice_no
        ) AS order_rank
    FROM mart_orders
    WHERE customer_id IS NOT NULL
)
SELECT
    customer_id,
    invoice_no AS first_invoice_no,
    invoice_date AS first_order_at,
    invoice_month AS cohort_month,
    country AS first_order_country
FROM ranked_orders
WHERE order_rank = 1;

CREATE UNIQUE INDEX idx_customer_first_purchase_customer
    ON mart_customer_first_purchase (customer_id);

DROP TABLE IF EXISTS mart_customer_purchase_summary;
CREATE TABLE mart_customer_purchase_summary AS
SELECT
    orders.customer_id,
    first_purchase.cohort_month,
    first_purchase.first_order_country,
    COUNT(*) AS order_count,
    COUNT(DISTINCT orders.invoice_month) AS active_month_count,
    ROUND(SUM(orders.revenue_gbp), 2) AS revenue_gbp,
    ROUND(AVG(orders.revenue_gbp), 2) AS average_order_value_gbp,
    MIN(orders.invoice_date) AS first_order_at,
    MAX(orders.invoice_date) AS last_order_at,
    CASE WHEN COUNT(*) >= 2 THEN 1 ELSE 0 END AS is_repeat_customer
FROM mart_orders AS orders
JOIN mart_customer_first_purchase AS first_purchase
    ON first_purchase.customer_id = orders.customer_id
WHERE orders.customer_id IS NOT NULL
GROUP BY
    orders.customer_id,
    first_purchase.cohort_month,
    first_purchase.first_order_country;

CREATE UNIQUE INDEX idx_customer_purchase_summary_customer
    ON mart_customer_purchase_summary (customer_id);

DROP TABLE IF EXISTS mart_overall_repeat_purchase;
CREATE TABLE mart_overall_repeat_purchase AS
SELECT
    COUNT(*) AS identified_customers,
    SUM(is_repeat_customer) AS repeat_customers,
    ROUND(1.0 * SUM(is_repeat_customer) / NULLIF(COUNT(*), 0), 6)
        AS repeat_purchase_rate,
    ROUND(SUM(revenue_gbp), 2) AS identified_revenue_gbp,
    ROUND(
        SUM(CASE WHEN is_repeat_customer = 1 THEN revenue_gbp ELSE 0 END),
        2
    ) AS repeat_customer_revenue_gbp,
    ROUND(
        SUM(CASE WHEN is_repeat_customer = 1 THEN revenue_gbp ELSE 0 END)
        / NULLIF(SUM(revenue_gbp), 0),
        6
    ) AS repeat_customer_revenue_share
FROM mart_customer_purchase_summary;

DROP TABLE IF EXISTS mart_repeat_purchase_by_market;
CREATE TABLE mart_repeat_purchase_by_market AS
SELECT
    first_order_country AS market,
    COUNT(*) AS identified_customers,
    SUM(is_repeat_customer) AS repeat_customers,
    ROUND(1.0 * SUM(is_repeat_customer) / NULLIF(COUNT(*), 0), 6)
        AS repeat_purchase_rate,
    ROUND(SUM(revenue_gbp), 2) AS identified_revenue_gbp,
    ROUND(
        SUM(CASE WHEN is_repeat_customer = 1 THEN revenue_gbp ELSE 0 END)
        / NULLIF(SUM(revenue_gbp), 0),
        6
    ) AS repeat_customer_revenue_share,
    CASE WHEN COUNT(*) >= 30 THEN 1 ELSE 0 END AS has_minimum_30_customers
FROM mart_customer_purchase_summary
GROUP BY first_order_country
ORDER BY identified_customers DESC;

DROP TABLE IF EXISTS mart_cohort_retention;
CREATE TABLE mart_cohort_retention AS
WITH RECURSIVE
month_bounds AS (
    SELECT
        MAX(invoice_month) AS partial_month,
        (
            SELECT MAX(invoice_month)
            FROM mart_orders
            WHERE invoice_month < (SELECT MAX(invoice_month) FROM mart_orders)
        ) AS last_complete_month
    FROM mart_orders
),
month_offsets(month_number) AS (
    SELECT 0
    UNION ALL
    SELECT month_number + 1
    FROM month_offsets, month_bounds
    WHERE month_number < (
        (CAST(SUBSTR(last_complete_month, 1, 4) AS INTEGER)
         - CAST(SUBSTR((SELECT MIN(cohort_month)
                       FROM mart_customer_first_purchase), 1, 4) AS INTEGER)) * 12
        + CAST(SUBSTR(last_complete_month, 6, 2) AS INTEGER)
        - CAST(SUBSTR((SELECT MIN(cohort_month)
                      FROM mart_customer_first_purchase), 6, 2) AS INTEGER)
    )
),
eligible_cohorts AS (
    SELECT
        cohort_month,
        COUNT(*) AS cohort_size
    FROM mart_customer_first_purchase, month_bounds
    WHERE cohort_month <= last_complete_month
    GROUP BY cohort_month
),
cohort_grid AS (
    SELECT
        cohorts.cohort_month,
        offsets.month_number,
        STRFTIME(
            '%Y-%m',
            DATE(
                cohorts.cohort_month || '-01',
                '+' || offsets.month_number || ' months'
            )
        ) AS activity_month,
        cohorts.cohort_size
    FROM eligible_cohorts AS cohorts
    CROSS JOIN month_offsets AS offsets
    CROSS JOIN month_bounds
    WHERE STRFTIME(
        '%Y-%m',
        DATE(
            cohorts.cohort_month || '-01',
            '+' || offsets.month_number || ' months'
        )
    ) <= last_complete_month
),
retained AS (
    SELECT
        first_purchase.cohort_month,
        activity.invoice_month AS activity_month,
        COUNT(DISTINCT activity.customer_id) AS retained_customers
    FROM mart_customer_first_purchase AS first_purchase
    JOIN mart_customer_month_activity AS activity
        ON activity.customer_id = first_purchase.customer_id
    CROSS JOIN month_bounds
    WHERE first_purchase.cohort_month <= last_complete_month
      AND activity.invoice_month <= last_complete_month
    GROUP BY first_purchase.cohort_month, activity.invoice_month
)
SELECT
    grid.cohort_month,
    grid.month_number,
    grid.activity_month,
    grid.cohort_size,
    COALESCE(retained.retained_customers, 0) AS retained_customers,
    ROUND(
        1.0 * COALESCE(retained.retained_customers, 0)
        / NULLIF(grid.cohort_size, 0),
        6
    ) AS retention_rate
FROM cohort_grid AS grid
LEFT JOIN retained
    ON retained.cohort_month = grid.cohort_month
   AND retained.activity_month = grid.activity_month
ORDER BY grid.cohort_month, grid.month_number;

CREATE UNIQUE INDEX idx_cohort_retention_grain
    ON mart_cohort_retention (cohort_month, month_number);

DROP TABLE IF EXISTS mart_retention_by_month_number;
CREATE TABLE mart_retention_by_month_number AS
SELECT
    month_number,
    COUNT(*) AS observable_cohorts,
    SUM(cohort_size) AS eligible_customers,
    SUM(retained_customers) AS retained_customers,
    ROUND(
        1.0 * SUM(retained_customers) / NULLIF(SUM(cohort_size), 0),
        6
    ) AS weighted_retention_rate
FROM mart_cohort_retention
GROUP BY month_number
ORDER BY month_number;

-- Matched month 1-3 view: use the same cohort set for all three offsets so
-- changes are not caused by different cohorts entering the denominator.
DROP TABLE IF EXISTS mart_matched_retention_month_1_to_3;
CREATE TABLE mart_matched_retention_month_1_to_3 AS
WITH eligible_cohorts AS (
    SELECT cohort_month
    FROM mart_cohort_retention
    GROUP BY cohort_month
    HAVING MAX(month_number) >= 3
)
SELECT
    retention.month_number,
    COUNT(*) AS matched_cohorts,
    SUM(retention.cohort_size) AS eligible_customers,
    SUM(retention.retained_customers) AS retained_customers,
    ROUND(
        1.0 * SUM(retention.retained_customers)
        / NULLIF(SUM(retention.cohort_size), 0),
        6
    ) AS matched_retention_rate
FROM mart_cohort_retention AS retention
JOIN eligible_cohorts
    ON eligible_cohorts.cohort_month = retention.cohort_month
WHERE retention.month_number BETWEEN 1 AND 3
GROUP BY retention.month_number
ORDER BY retention.month_number;
