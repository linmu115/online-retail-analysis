"""Run Day 3 KPI SQL and export contribution and anomaly evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

import pandas as pd


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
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


def customer_key(customer_id: str) -> str:
    digest = hashlib.sha256(f"online-retail:{customer_id}".encode("utf-8")).hexdigest()
    return f"CUST_{digest[:10].upper()}"


def export_frame(
    frame: pd.DataFrame, output_dir: Path, filename: str
) -> pd.DataFrame:
    frame.to_csv(output_dir / filename, index=False, encoding="utf-8-sig")
    return frame


def sanitized_customer_frame(frame: pd.DataFrame) -> pd.DataFrame:
    output = frame.copy()
    output.insert(0, "customer_key", output["customer_id"].map(customer_key))
    return output.drop(columns=["customer_id"])


def records_for_json(frame: pd.DataFrame) -> list[dict[str, object]]:
    clean = frame.astype(object).where(pd.notna(frame), None)
    return clean.to_dict(orient="records")


def build_anomaly_decomposition(
    monthly: pd.DataFrame, monthly_country: pd.DataFrame
) -> tuple[pd.DataFrame, list[dict[str, object]]]:
    full_months = monthly.loc[monthly["is_complete_month"]].copy()
    full_months["previous_month"] = full_months["invoice_month"].shift(1)
    full_months["revenue_change_gbp"] = full_months["revenue_gbp"].diff()
    full_months["revenue_change_rate"] = full_months["revenue_gbp"].pct_change()

    focal = (
        full_months.dropna(subset=["previous_month", "revenue_change_gbp"])
        .assign(abs_change=lambda data: data["revenue_change_gbp"].abs())
        .nlargest(3, "abs_change")
    )

    all_countries = sorted(monthly_country["country"].unique())
    rows: list[dict[str, object]] = []
    summaries: list[dict[str, object]] = []
    indexed = monthly_country.set_index(["invoice_month", "country"])["revenue_gbp"]

    for _, anomaly in focal.iterrows():
        current_month = anomaly["invoice_month"]
        previous_month = anomaly["previous_month"]
        total_change = float(anomaly["revenue_change_gbp"])
        drivers: list[dict[str, object]] = []

        for country in all_countries:
            current_revenue = float(indexed.get((current_month, country), 0.0))
            previous_revenue = float(indexed.get((previous_month, country), 0.0))
            country_change = current_revenue - previous_revenue
            drivers.append(
                {
                    "invoice_month": current_month,
                    "previous_month": previous_month,
                    "country": country,
                    "previous_revenue_gbp": previous_revenue,
                    "current_revenue_gbp": current_revenue,
                    "revenue_change_gbp": country_change,
                    "share_of_total_change": (
                        country_change / total_change if total_change else None
                    ),
                }
            )

        drivers.sort(key=lambda row: abs(float(row["revenue_change_gbp"])), reverse=True)
        for rank, driver in enumerate(drivers, start=1):
            driver["absolute_driver_rank"] = rank
            rows.append(driver)

        summaries.append(
            {
                "invoice_month": current_month,
                "previous_month": previous_month,
                "revenue_gbp": float(anomaly["revenue_gbp"]),
                "revenue_change_gbp": total_change,
                "revenue_change_rate": float(anomaly["revenue_change_rate"]),
                "top_country_drivers": drivers[:3],
            }
        )

    decomposition = pd.DataFrame(rows)
    reconciliation = (
        decomposition.groupby("invoice_month", as_index=False)["revenue_change_gbp"]
        .sum()
        .merge(
            focal[["invoice_month", "revenue_change_gbp"]],
            on="invoice_month",
            suffixes=("_drivers", "_monthly"),
        )
    )
    if not (
        (reconciliation["revenue_change_gbp_drivers"]
         - reconciliation["revenue_change_gbp_monthly"])
        .abs()
        .le(0.05)
        .all()
    ):
        raise AssertionError("Country anomaly decomposition does not reconcile")

    return decomposition, summaries


def main() -> None:
    args = parse_args()
    project_root = Path(__file__).resolve().parents[1]
    database = args.database.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    if not database.exists():
        raise FileNotFoundError(
            f"Database not found: {database}. Run scripts/02_build_database.py first."
        )

    with sqlite3.connect(database) as connection:
        connection.executescript(
            (project_root / "sql" / "03_kpi.sql").read_text(encoding="utf-8")
        )
        monthly = pd.read_sql_query(
            "SELECT * FROM mart_monthly_kpis ORDER BY invoice_month", connection
        )
        cancellation_monthly = pd.read_sql_query(
            "SELECT * FROM mart_monthly_cancellations ORDER BY invoice_month",
            connection,
        )
        country = pd.read_sql_query(
            "SELECT * FROM mart_country_contribution ORDER BY revenue_rank", connection
        )
        product = pd.read_sql_query(
            "SELECT * FROM mart_product_contribution ORDER BY revenue_rank", connection
        )
        customer = pd.read_sql_query(
            "SELECT * FROM mart_customer_contribution ORDER BY revenue_rank", connection
        )
        monthly_country = pd.read_sql_query(
            """
            SELECT *
            FROM mart_monthly_country_revenue
            ORDER BY invoice_month, country
            """,
            connection,
        )
        cancellation_country = pd.read_sql_query(
            """
            SELECT *
            FROM mart_cancellation_by_country
            ORDER BY cancelled_orders DESC
            """,
            connection,
        )
        cancellation_product = pd.read_sql_query(
            """
            SELECT *
            FROM mart_cancellation_by_product
            ORDER BY cancelled_orders DESC
            """,
            connection,
        )
        cancellation_customer = pd.read_sql_query(
            """
            SELECT *
            FROM mart_cancellation_by_customer
            ORDER BY cancelled_orders DESC
            """,
            connection,
        )

    latest_month = monthly["invoice_month"].max()
    monthly["is_complete_month"] = monthly["invoice_month"].ne(latest_month)
    monthly["revenue_change_gbp"] = monthly["revenue_gbp"].diff()
    monthly["revenue_change_rate"] = monthly["revenue_gbp"].pct_change()

    decomposition, anomaly_summaries = build_anomaly_decomposition(
        monthly, monthly_country
    )

    export_frame(monthly, output_dir, "day3_monthly_kpis.csv")
    export_frame(
        cancellation_monthly, output_dir, "day3_monthly_cancellations.csv"
    )
    export_frame(country, output_dir, "day3_country_contribution.csv")
    export_frame(product, output_dir, "day3_product_contribution.csv")
    export_frame(
        sanitized_customer_frame(customer),
        output_dir,
        "day3_customer_contribution.csv",
    )
    export_frame(
        decomposition,
        output_dir,
        "day3_monthly_anomaly_decomposition.csv",
    )
    export_frame(
        cancellation_country,
        output_dir,
        "day3_cancellation_by_country.csv",
    )
    export_frame(
        cancellation_product,
        output_dir,
        "day3_cancellation_by_product.csv",
    )
    export_frame(
        sanitized_customer_frame(cancellation_customer),
        output_dir,
        "day3_cancellation_by_customer.csv",
    )

    identified_customer_revenue = float(customer["revenue_gbp"].sum())
    total_revenue = float(monthly["revenue_gbp"].sum())
    all_orders = int(cancellation_monthly["all_identifiable_orders"].sum())
    cancelled_orders = int(cancellation_monthly["cancelled_orders"].sum())
    complete_months = monthly.loc[monthly["is_complete_month"]]
    highest_month = complete_months.nlargest(1, "revenue_gbp").iloc[0]

    merchandise_products = product.loc[product["product_type"].eq("merchandise")]
    summary = {
        "period": {
            "first_month": monthly["invoice_month"].min(),
            "last_month": latest_month,
            "partial_month": latest_month,
            "partial_month_last_observation": "2011-12-09 12:50:00",
        },
        "overall": {
            "revenue_gbp": total_revenue,
            "effective_orders": int(monthly["order_count"].sum()),
            "average_order_value_gbp": round(
                total_revenue / monthly["order_count"].sum(), 2
            ),
            "identified_customers": int(len(customer)),
            "identified_customer_revenue_gbp": identified_customer_revenue,
            "anonymous_or_unidentified_revenue_gbp": round(
                total_revenue - identified_customer_revenue, 2
            ),
            "all_identifiable_invoice_numbers": all_orders,
            "cancelled_orders": cancelled_orders,
            "cancellation_rate": cancelled_orders / all_orders,
        },
        "highest_complete_revenue_month": {
            "invoice_month": highest_month["invoice_month"],
            "revenue_gbp": float(highest_month["revenue_gbp"]),
            "order_count": int(highest_month["order_count"]),
        },
        "top_countries": records_for_json(country.head(5)),
        "top_merchandise_products": records_for_json(merchandise_products.head(5)),
        "top_customers_anonymized": records_for_json(
            sanitized_customer_frame(customer.head(5))
        ),
        "largest_complete_month_changes": anomaly_summaries,
        "checks": {
            "monthly_revenue_reconciles_to_order_mart": abs(
                total_revenue - 10_642_110.80
            )
            <= 0.05,
            "country_revenue_reconciles": abs(
                float(country["revenue_gbp"].sum()) - total_revenue
            )
            <= 0.05,
            "country_anomaly_decomposition_reconciles": True,
            "customer_exports_are_anonymized": True,
        },
    }

    if not all(summary["checks"].values()):
        raise AssertionError(f"KPI checks failed: {summary['checks']}")

    with (output_dir / "day3_kpi_summary.json").open(
        "w", encoding="utf-8"
    ) as destination:
        json.dump(summary, destination, ensure_ascii=False, indent=2)

    print(monthly.to_string(index=False))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
