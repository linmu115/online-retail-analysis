-- Day 2: raw transaction table.
-- SQLite stores the source timestamp as ISO-8601 text for deterministic parsing.

DROP TABLE IF EXISTS raw_online_retail;

CREATE TABLE raw_online_retail (
    source_row_id INTEGER PRIMARY KEY,
    invoice_no TEXT NOT NULL,
    stock_code TEXT NOT NULL,
    description TEXT,
    quantity INTEGER NOT NULL,
    invoice_date TEXT NOT NULL,
    unit_price REAL NOT NULL,
    customer_id TEXT,
    country TEXT NOT NULL
);

CREATE INDEX idx_raw_invoice_no
    ON raw_online_retail (invoice_no);

CREATE INDEX idx_raw_invoice_date
    ON raw_online_retail (invoice_date);

CREATE INDEX idx_raw_customer_id
    ON raw_online_retail (customer_id);

CREATE INDEX idx_raw_stock_code
    ON raw_online_retail (stock_code);

