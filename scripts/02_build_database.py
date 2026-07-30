"""Build the SQLite raw, cleaning, and order layers from the UCI workbook."""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

import pandas as pd


SOURCE_TO_DATABASE_COLUMNS = {
    "InvoiceNo": "invoice_no",
    "StockCode": "stock_code",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "invoice_date",
    "UnitPrice": "unit_price",
    "CustomerID": "customer_id",
    "Country": "country",
}


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=project_root / "data" / "raw" / "Online Retail.xlsx",
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=project_root / "data" / "processed" / "online_retail.db",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=project_root / "results",
    )
    return parser.parse_args()


def read_sql(project_root: Path, filename: str) -> str:
    return (project_root / "sql" / filename).read_text(encoding="utf-8")


def normalize_source(workbook: Path) -> pd.DataFrame:
    source = pd.read_excel(workbook, sheet_name="Online Retail")
    source = source.rename(columns=SOURCE_TO_DATABASE_COLUMNS)
    source.insert(0, "source_row_id", range(1, len(source) + 1))

    for column in ("invoice_no", "stock_code"):
        source[column] = source[column].astype("string").str.strip()
    source["description"] = source["description"].astype("string").str.strip()
    source["customer_id"] = (
        source["customer_id"]
        .astype("string")
        .str.replace(r"\.0$", "", regex=True)
        .str.strip()
    )
    source["country"] = source["country"].astype("string").str.strip()
    source["invoice_date"] = pd.to_datetime(source["invoice_date"]).dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    return source


def scalar(connection: sqlite3.Connection, query: str) -> int | float:
    return connection.execute(query).fetchone()[0]


def main() -> None:
    args = parse_args()
    project_root = Path(__file__).resolve().parents[1]
    workbook = args.input.resolve()
    database = args.database.resolve()
    output_dir = args.output_dir.resolve()
    database.parent.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not workbook.exists():
        raise FileNotFoundError(f"Source workbook not found: {workbook}")

    source = normalize_source(workbook)

    with sqlite3.connect(database) as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = NORMAL")
        connection.executescript(read_sql(project_root, "01_schema.sql"))
        source.to_sql(
            "raw_online_retail",
            connection,
            if_exists="append",
            index=False,
            chunksize=20_000,
        )
        connection.executescript(read_sql(project_root, "02_cleaning.sql"))

        audit = pd.read_sql_query(
            "SELECT * FROM audit_cleaning_steps ORDER BY step_order", connection
        )
        audit.to_csv(
            output_dir / "day2_cleaning_audit.csv",
            index=False,
            encoding="utf-8-sig",
        )

        raw_rows = scalar(connection, "SELECT COUNT(*) FROM raw_online_retail")
        effective_lines = scalar(
            connection, "SELECT COUNT(*) FROM vw_clean_sales_lines"
        )
        effective_orders = scalar(connection, "SELECT COUNT(*) FROM mart_orders")
        distinct_effective_invoices = scalar(
            connection,
            "SELECT COUNT(DISTINCT invoice_no) FROM vw_clean_sales_lines",
        )
        cancelled_orders = scalar(
            connection, "SELECT COUNT(*) FROM mart_cancelled_orders"
        )
        order_revenue = scalar(
            connection, "SELECT ROUND(SUM(revenue_gbp), 2) FROM mart_orders"
        )
        line_revenue = scalar(
            connection,
            "SELECT ROUND(SUM(line_revenue_gbp), 2) FROM vw_clean_sales_lines",
        )
        invalid_effective_lines = scalar(
            connection,
            """
            SELECT COUNT(*)
            FROM vw_clean_sales_lines
            WHERE invoice_no LIKE 'C%'
               OR quantity <= 0
               OR unit_price <= 0
            """,
        )
        multi_customer_orders = scalar(
            connection,
            """
            SELECT COUNT(*)
            FROM (
                SELECT invoice_no
                FROM vw_clean_sales_lines
                GROUP BY invoice_no
                HAVING COUNT(DISTINCT customer_id) > 1
            )
            """,
        )
        multi_country_orders = scalar(
            connection,
            """
            SELECT COUNT(*)
            FROM (
                SELECT invoice_no
                FROM vw_clean_sales_lines
                GROUP BY invoice_no
                HAVING COUNT(DISTINCT country) > 1
            )
            """,
        )
        multi_timestamp_orders = scalar(
            connection,
            """
            SELECT COUNT(*)
            FROM (
                SELECT invoice_no
                FROM vw_clean_sales_lines
                GROUP BY invoice_no
                HAVING COUNT(DISTINCT invoice_date) > 1
            )
            """,
        )

        if raw_rows != len(source):
            raise AssertionError(f"Raw row mismatch: database={raw_rows}, source={len(source)}")
        if effective_orders != distinct_effective_invoices:
            raise AssertionError("Order mart is not unique at invoice_no grain")
        if invalid_effective_lines != 0:
            raise AssertionError("Effective sales view contains invalid rows")
        if abs(order_revenue - line_revenue) > 0.05:
            raise AssertionError(
                f"Revenue does not reconcile: orders={order_revenue}, lines={line_revenue}"
            )
        if multi_customer_orders != 0 or multi_country_orders != 0:
            raise AssertionError(
                "Invoice grain is ambiguous for customer_id or country: "
                f"customer conflicts={multi_customer_orders}, "
                f"country conflicts={multi_country_orders}"
            )

        database_summary = {
            "database": str(database.relative_to(project_root)),
            "raw_rows": int(raw_rows),
            "effective_sales_lines": int(effective_lines),
            "effective_orders": int(effective_orders),
            "cancelled_orders": int(cancelled_orders),
            "effective_revenue_gbp": float(line_revenue),
            "invoice_grain_observations": {
                "multi_customer_orders": int(multi_customer_orders),
                "multi_country_orders": int(multi_country_orders),
                "multi_timestamp_orders": int(multi_timestamp_orders),
                "timestamp_policy": "use the earliest line timestamp per invoice",
            },
            "checks": {
                "raw_rows_match_source": True,
                "order_grain_unique": True,
                "effective_lines_obey_rules": True,
                "order_and_line_revenue_reconcile": True,
                "customer_and_country_unique_within_invoice": True,
            },
        }

    with (output_dir / "day2_database_summary.json").open(
        "w", encoding="utf-8"
    ) as destination:
        json.dump(database_summary, destination, ensure_ascii=False, indent=2)

    print(audit.to_string(index=False))
    print(json.dumps(database_summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
