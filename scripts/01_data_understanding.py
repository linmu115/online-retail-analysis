"""Profile the UCI Online Retail workbook without modifying the source file."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd


EXPECTED_COLUMNS = [
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
]


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=project_root / "data" / "raw" / "Online Retail.xlsx",
        help="Path to the original UCI workbook.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=project_root / "results",
        help="Directory for compact profiling outputs.",
    )
    return parser.parse_args()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_scalar(value: object) -> object:
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def main() -> None:
    args = parse_args()
    input_path = args.input.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Source workbook not found: {input_path}. See data/README.md for download instructions."
        )

    transactions = pd.read_excel(input_path, sheet_name="Online Retail")
    missing_columns = sorted(set(EXPECTED_COLUMNS) - set(transactions.columns))
    unexpected_columns = sorted(set(transactions.columns) - set(EXPECTED_COLUMNS))
    if missing_columns:
        raise ValueError(f"Missing expected columns: {missing_columns}")

    invoice_text = transactions["InvoiceNo"].astype("string").str.strip()
    stock_text = transactions["StockCode"].astype("string").str.strip()
    customer_text = transactions["CustomerID"].astype("string").str.replace(
        r"\.0$", "", regex=True
    )
    cancellation_mask = invoice_text.str.upper().str.startswith("C", na=False)
    positive_quantity = transactions["Quantity"].gt(0)
    positive_price = transactions["UnitPrice"].gt(0)
    exact_duplicate_mask = transactions.duplicated(keep=False)
    exact_duplicate_rows_removed = int(transactions.duplicated(keep="first").sum())

    line_revenue = transactions["Quantity"] * transactions["UnitPrice"]
    valid_positive_revenue = line_revenue[
        (~cancellation_mask) & positive_quantity & positive_price
    ]
    q1 = valid_positive_revenue.quantile(0.25)
    q3 = valid_positive_revenue.quantile(0.75)
    iqr_upper = q3 + 1.5 * (q3 - q1)

    column_profile = pd.DataFrame(
        {
            "column": transactions.columns,
            "dtype": [str(transactions[col].dtype) for col in transactions.columns],
            "missing_count": [
                int(transactions[col].isna().sum()) for col in transactions.columns
            ],
            "missing_rate": [
                float(transactions[col].isna().mean()) for col in transactions.columns
            ],
            "distinct_non_null": [
                int(transactions[col].nunique(dropna=True))
                for col in transactions.columns
            ],
        }
    )
    column_profile.to_csv(
        output_dir / "day1_column_profile.csv", index=False, encoding="utf-8-sig"
    )

    issue_rows = [
        ("exact_duplicate_rows_affected", int(exact_duplicate_mask.sum())),
        ("exact_duplicate_rows_removed_keep_first", exact_duplicate_rows_removed),
        ("cancelled_line_items", int(cancellation_mask.sum())),
        ("cancelled_invoices", int(invoice_text[cancellation_mask].nunique())),
        ("missing_customer_id_rows", int(customer_text.isna().sum())),
        ("missing_description_rows", int(transactions["Description"].isna().sum())),
        ("quantity_non_positive_rows", int((~positive_quantity).sum())),
        ("unit_price_non_positive_rows", int((~positive_price).sum())),
        ("unit_price_zero_rows", int(transactions["UnitPrice"].eq(0).sum())),
        ("unit_price_negative_rows", int(transactions["UnitPrice"].lt(0).sum())),
        (
            "positive_line_revenue_above_iqr_upper_rows",
            int(valid_positive_revenue.gt(iqr_upper).sum()),
        ),
    ]
    issue_summary = pd.DataFrame(issue_rows, columns=["check", "row_or_invoice_count"])
    issue_summary.to_csv(
        output_dir / "day1_issue_summary.csv", index=False, encoding="utf-8-sig"
    )

    profile = {
        "source": {
            "dataset": "UCI Online Retail",
            "file": input_path.name,
            "sha256": sha256(input_path),
            "sheet": "Online Retail",
        },
        "shape": {
            "rows": int(len(transactions)),
            "columns": int(len(transactions.columns)),
            "expected_columns": EXPECTED_COLUMNS,
            "unexpected_columns": unexpected_columns,
        },
        "coverage": {
            "invoice_date_min": transactions["InvoiceDate"].min().isoformat(),
            "invoice_date_max": transactions["InvoiceDate"].max().isoformat(),
            "distinct_invoices": int(invoice_text.nunique()),
            "distinct_stock_codes": int(stock_text.nunique()),
            "distinct_identified_customers": int(customer_text.nunique()),
            "countries": int(transactions["Country"].nunique(dropna=True)),
        },
        "quality": {
            "exact_duplicate_rows_removed_keep_first": exact_duplicate_rows_removed,
            "cancelled_line_items": int(cancellation_mask.sum()),
            "cancelled_invoices": int(invoice_text[cancellation_mask].nunique()),
            "missing_customer_id_rows": int(customer_text.isna().sum()),
            "missing_description_rows": int(transactions["Description"].isna().sum()),
            "quantity_non_positive_rows": int((~positive_quantity).sum()),
            "unit_price_non_positive_rows": int((~positive_price).sum()),
        },
        "positive_line_revenue_gbp": {
            "count": int(valid_positive_revenue.count()),
            "min": json_scalar(valid_positive_revenue.min()),
            "p25": json_scalar(q1),
            "median": json_scalar(valid_positive_revenue.median()),
            "p75": json_scalar(q3),
            "p95": json_scalar(valid_positive_revenue.quantile(0.95)),
            "p99": json_scalar(valid_positive_revenue.quantile(0.99)),
            "max": json_scalar(valid_positive_revenue.max()),
            "iqr_upper_fence": json_scalar(iqr_upper),
            "rows_above_iqr_upper_fence": int(
                valid_positive_revenue.gt(iqr_upper).sum()
            ),
            "policy": "flag for review; do not automatically delete or winsorize",
        },
    }
    with (output_dir / "day1_dataset_profile.json").open(
        "w", encoding="utf-8"
    ) as destination:
        json.dump(profile, destination, ensure_ascii=False, indent=2)

    print(json.dumps(profile, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
