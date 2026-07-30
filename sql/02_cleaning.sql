-- Day 2: deduplication, line classification, effective sales, order marts,
-- cancellation orders, and a cleaning audit trail.

DROP VIEW IF EXISTS vw_ranked_retail_lines;
CREATE VIEW vw_ranked_retail_lines AS
SELECT
    source_row_id,
    TRIM(invoice_no) AS invoice_no,
    TRIM(stock_code) AS stock_code,
    NULLIF(TRIM(description), '') AS description,
    quantity,
    invoice_date,
    unit_price,
    NULLIF(TRIM(customer_id), '') AS customer_id,
    TRIM(country) AS country,
    CASE
        WHEN UPPER(TRIM(invoice_no)) LIKE 'C%' THEN 1
        ELSE 0
    END AS is_cancelled,
    CASE WHEN quantity > 0 THEN 1 ELSE 0 END AS has_positive_quantity,
    CASE WHEN unit_price > 0 THEN 1 ELSE 0 END AS has_positive_unit_price,
    CASE
        WHEN NULLIF(TRIM(customer_id), '') IS NOT NULL THEN 1
        ELSE 0
    END AS has_customer_id,
    quantity * unit_price AS signed_line_amount_gbp,
    ROW_NUMBER() OVER (
        PARTITION BY
            invoice_no,
            stock_code,
            description,
            quantity,
            invoice_date,
            unit_price,
            customer_id,
            country
        ORDER BY source_row_id
    ) AS exact_duplicate_rank
FROM raw_online_retail;

DROP VIEW IF EXISTS vw_deduplicated_retail_lines;
CREATE VIEW vw_deduplicated_retail_lines AS
SELECT *
FROM vw_ranked_retail_lines
WHERE exact_duplicate_rank = 1;

-- Effective sales retain anonymous orders for sales KPIs. Customer-dependent
-- analyses apply customer_id IS NOT NULL in their own SQL.
DROP VIEW IF EXISTS vw_clean_sales_lines;
CREATE VIEW vw_clean_sales_lines AS
SELECT
    source_row_id,
    invoice_no,
    stock_code,
    COALESCE(description, 'UNKNOWN DESCRIPTION') AS description,
    quantity,
    invoice_date,
    SUBSTR(invoice_date, 1, 7) AS invoice_month,
    unit_price,
    customer_id,
    country,
    quantity * unit_price AS line_revenue_gbp
FROM vw_deduplicated_retail_lines
WHERE is_cancelled = 0
  AND has_positive_quantity = 1
  AND has_positive_unit_price = 1;

DROP TABLE IF EXISTS mart_orders;
CREATE TABLE mart_orders AS
SELECT
    invoice_no,
    -- 42 invoices contain more than one line timestamp; use the earliest line
    -- timestamp as the order timestamp and disclose this in the quality notes.
    MIN(invoice_date) AS invoice_date,
    SUBSTR(MIN(invoice_date), 1, 7) AS invoice_month,
    MIN(customer_id) AS customer_id,
    MIN(country) AS country,
    COUNT(*) AS line_item_count,
    COUNT(DISTINCT stock_code) AS distinct_product_count,
    SUM(quantity) AS units,
    ROUND(SUM(line_revenue_gbp), 2) AS revenue_gbp
FROM vw_clean_sales_lines
GROUP BY invoice_no;

CREATE UNIQUE INDEX idx_mart_orders_invoice_no
    ON mart_orders (invoice_no);

CREATE INDEX idx_mart_orders_invoice_month
    ON mart_orders (invoice_month);

CREATE INDEX idx_mart_orders_customer_id
    ON mart_orders (customer_id);

DROP TABLE IF EXISTS mart_cancelled_orders;
CREATE TABLE mart_cancelled_orders AS
SELECT
    invoice_no,
    MIN(invoice_date) AS invoice_date,
    SUBSTR(MIN(invoice_date), 1, 7) AS invoice_month,
    MIN(customer_id) AS customer_id,
    MIN(country) AS country,
    COUNT(*) AS cancelled_line_count,
    COUNT(DISTINCT stock_code) AS distinct_product_count,
    SUM(ABS(quantity)) AS cancelled_units,
    ROUND(SUM(ABS(quantity * unit_price)), 2) AS cancelled_value_gbp
FROM vw_deduplicated_retail_lines
WHERE is_cancelled = 1
GROUP BY invoice_no;

CREATE UNIQUE INDEX idx_mart_cancelled_orders_invoice_no
    ON mart_cancelled_orders (invoice_no);

DROP TABLE IF EXISTS audit_cleaning_steps;
CREATE TABLE audit_cleaning_steps (
    step_order INTEGER PRIMARY KEY,
    step_name TEXT NOT NULL,
    retained_rows INTEGER NOT NULL,
    removed_from_previous_step INTEGER NOT NULL,
    rule_description TEXT NOT NULL
);

INSERT INTO audit_cleaning_steps
WITH step_counts AS (
    SELECT
        1 AS step_order,
        'raw_rows' AS step_name,
        COUNT(*) AS retained_rows,
        '原始 Excel 明细行，不做修改' AS rule_description
    FROM raw_online_retail

    UNION ALL

    SELECT
        2,
        'after_exact_deduplication',
        COUNT(*),
        '八个业务字段完全相同的明细仅保留 source_row_id 最小的一条'
    FROM vw_deduplicated_retail_lines

    UNION ALL

    SELECT
        3,
        'after_cancelled_invoice_exclusion',
        COUNT(*),
        '订单号以 C 开头的取消明细不进入有效销售'
    FROM vw_deduplicated_retail_lines
    WHERE is_cancelled = 0

    UNION ALL

    SELECT
        4,
        'after_non_positive_quantity_exclusion',
        COUNT(*),
        '非取消订单中 Quantity <= 0 的明细不进入有效销售'
    FROM vw_deduplicated_retail_lines
    WHERE is_cancelled = 0
      AND has_positive_quantity = 1

    UNION ALL

    SELECT
        5,
        'effective_sales_lines',
        COUNT(*),
        '再排除 UnitPrice <= 0；缺失客户 ID 仍可进入销售 KPI'
    FROM vw_clean_sales_lines
),
steps_with_previous AS (
    SELECT
        step_order,
        step_name,
        retained_rows,
        LAG(retained_rows, 1, retained_rows) OVER (ORDER BY step_order)
            AS previous_retained_rows,
        rule_description
    FROM step_counts
)
SELECT
    step_order,
    step_name,
    retained_rows,
    previous_retained_rows - retained_rows AS removed_from_previous_step,
    rule_description
FROM steps_with_previous
ORDER BY step_order;
