-- Day 5: RFM metrics, percentile scores, mutually exclusive segments, and
-- segment-level sales/repeat/cancellation comparisons.

DROP TABLE IF EXISTS mart_rfm_customer;
CREATE TABLE mart_rfm_customer AS
WITH snapshot AS (
    SELECT DATE(MAX(invoice_date), '+1 day') AS snapshot_date
    FROM mart_orders
),
rfm_base AS (
    SELECT
        orders.customer_id,
        MIN(orders.country) AS primary_country,
        COUNT(DISTINCT orders.country) AS country_count,
        snapshot.snapshot_date,
        CAST(
            JULIANDAY(snapshot.snapshot_date)
            - JULIANDAY(DATE(MAX(orders.invoice_date)))
            AS INTEGER
        ) AS recency_days,
        COUNT(*) AS frequency_orders,
        ROUND(SUM(orders.revenue_gbp), 2) AS monetary_gbp,
        MIN(orders.invoice_date) AS first_order_at,
        MAX(orders.invoice_date) AS last_order_at
    FROM mart_orders AS orders
    CROSS JOIN snapshot
    WHERE orders.customer_id IS NOT NULL
    GROUP BY orders.customer_id, snapshot.snapshot_date
),
rfm_percentiles AS (
    SELECT
        *,
        PERCENT_RANK() OVER (ORDER BY recency_days DESC) AS recency_percentile,
        PERCENT_RANK() OVER (ORDER BY frequency_orders ASC)
            AS frequency_percentile,
        PERCENT_RANK() OVER (ORDER BY monetary_gbp ASC) AS monetary_percentile
    FROM rfm_base
),
rfm_scores AS (
    SELECT
        *,
        CASE
            WHEN recency_percentile < 0.20 THEN 1
            WHEN recency_percentile < 0.40 THEN 2
            WHEN recency_percentile < 0.60 THEN 3
            WHEN recency_percentile < 0.80 THEN 4
            ELSE 5
        END AS recency_score,
        CASE
            WHEN frequency_percentile < 0.20 THEN 1
            WHEN frequency_percentile < 0.40 THEN 2
            WHEN frequency_percentile < 0.60 THEN 3
            WHEN frequency_percentile < 0.80 THEN 4
            ELSE 5
        END AS frequency_score,
        CASE
            WHEN monetary_percentile < 0.20 THEN 1
            WHEN monetary_percentile < 0.40 THEN 2
            WHEN monetary_percentile < 0.60 THEN 3
            WHEN monetary_percentile < 0.80 THEN 4
            ELSE 5
        END AS monetary_score
    FROM rfm_percentiles
)
SELECT
    customer_id,
    primary_country,
    country_count,
    snapshot_date,
    recency_days,
    frequency_orders,
    monetary_gbp,
    first_order_at,
    last_order_at,
    recency_score,
    frequency_score,
    monetary_score,
    CAST(recency_score AS TEXT)
        || CAST(frequency_score AS TEXT)
        || CAST(monetary_score AS TEXT) AS rfm_code,
    CASE
        WHEN recency_score >= 4
         AND frequency_score >= 4
         AND monetary_score >= 4
            THEN 'Champions'
        WHEN recency_score <= 2
         AND (frequency_score >= 3 OR monetary_score >= 4)
            THEN 'High Value At Risk'
        WHEN recency_score >= 3
         AND frequency_score >= 4
            THEN 'Loyal'
        WHEN recency_score >= 4
         AND frequency_score BETWEEN 2 AND 3
            THEN 'Potential'
        WHEN recency_score >= 4
         AND frequency_score = 1
            THEN 'New Customers'
        WHEN recency_score <= 2
         AND frequency_score <= 2
         AND monetary_score <= 3
            THEN 'Hibernating'
        ELSE 'Needs Attention'
    END AS rfm_segment
FROM rfm_scores;

CREATE UNIQUE INDEX idx_rfm_customer_customer
    ON mart_rfm_customer (customer_id);

CREATE INDEX idx_rfm_customer_segment
    ON mart_rfm_customer (rfm_segment);

DROP TABLE IF EXISTS mart_rfm_segment_summary;
CREATE TABLE mart_rfm_segment_summary AS
WITH segment_metrics AS (
    SELECT
        rfm.rfm_segment,
        COUNT(*) AS customer_count,
        ROUND(SUM(rfm.monetary_gbp), 2) AS revenue_gbp,
        ROUND(AVG(rfm.recency_days), 2) AS average_recency_days,
        ROUND(AVG(rfm.frequency_orders), 2) AS average_frequency_orders,
        ROUND(AVG(rfm.monetary_gbp), 2) AS average_monetary_gbp,
        SUM(CASE WHEN rfm.frequency_orders >= 2 THEN 1 ELSE 0 END)
            AS repeat_customers,
        SUM(COALESCE(cancelled.cancelled_orders, 0)) AS cancelled_orders,
        SUM(rfm.frequency_orders) AS effective_orders
    FROM mart_rfm_customer AS rfm
    LEFT JOIN mart_cancellation_by_customer AS cancelled
        ON cancelled.customer_id = rfm.customer_id
    GROUP BY rfm.rfm_segment
)
SELECT
    rfm_segment,
    customer_count,
    ROUND(1.0 * customer_count / SUM(customer_count) OVER (), 6)
        AS customer_share,
    revenue_gbp,
    ROUND(revenue_gbp / SUM(revenue_gbp) OVER (), 6) AS revenue_share,
    average_recency_days,
    average_frequency_orders,
    average_monetary_gbp,
    repeat_customers,
    ROUND(1.0 * repeat_customers / NULLIF(customer_count, 0), 6)
        AS repeat_purchase_rate,
    cancelled_orders,
    effective_orders,
    ROUND(
        1.0 * cancelled_orders
        / NULLIF(cancelled_orders + effective_orders, 0),
        6
    ) AS customer_order_cancellation_rate,
    CASE rfm_segment
        WHEN 'Champions' THEN 1
        WHEN 'Loyal' THEN 2
        WHEN 'Potential' THEN 3
        WHEN 'New Customers' THEN 4
        WHEN 'High Value At Risk' THEN 5
        WHEN 'Needs Attention' THEN 6
        WHEN 'Hibernating' THEN 7
        ELSE 99
    END AS segment_sort_order
FROM segment_metrics
ORDER BY segment_sort_order;

