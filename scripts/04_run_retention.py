"""Run Day 4 cohort retention and repeat-purchase analysis."""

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


def export(frame: pd.DataFrame, output_dir: Path, name: str) -> None:
    frame.to_csv(output_dir / name, index=False, encoding="utf-8-sig")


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
            (project_root / "sql" / "04_cohort_retention.sql").read_text(
                encoding="utf-8"
            )
        )
        overall = pd.read_sql_query(
            "SELECT * FROM mart_overall_repeat_purchase", connection
        )
        by_market = pd.read_sql_query(
            """
            SELECT *
            FROM mart_repeat_purchase_by_market
            ORDER BY identified_customers DESC, market
            """,
            connection,
        )
        cohort = pd.read_sql_query(
            """
            SELECT *
            FROM mart_cohort_retention
            ORDER BY cohort_month, month_number
            """,
            connection,
        )
        curve = pd.read_sql_query(
            """
            SELECT *
            FROM mart_retention_by_month_number
            ORDER BY month_number
            """,
            connection,
        )
        matched_curve = pd.read_sql_query(
            """
            SELECT *
            FROM mart_matched_retention_month_1_to_3
            ORDER BY month_number
            """,
            connection,
        )
        customer = pd.read_sql_query(
            """
            SELECT *
            FROM mart_customer_purchase_summary
            ORDER BY revenue_gbp DESC
            """,
            connection,
        )

    if not cohort["retention_rate"].between(0, 1).all():
        raise AssertionError("Retention rate outside [0, 1]")
    if not cohort["retained_customers"].le(cohort["cohort_size"]).all():
        raise AssertionError("Retained customers exceed cohort size")
    if not cohort.loc[cohort["month_number"].eq(0), "retention_rate"].eq(1).all():
        raise AssertionError("Month 0 retention must equal 100%")

    overall_row = overall.iloc[0]
    market_customer_total = int(by_market["identified_customers"].sum())
    market_repeat_total = int(by_market["repeat_customers"].sum())
    if market_customer_total != int(overall_row["identified_customers"]):
        raise AssertionError("Market customer total does not reconcile")
    if market_repeat_total != int(overall_row["repeat_customers"]):
        raise AssertionError("Market repeat-customer total does not reconcile")
    if matched_curve["eligible_customers"].nunique() != 1:
        raise AssertionError("Matched month 1-3 retention must use one denominator")

    retention_matrix = cohort.pivot(
        index="cohort_month", columns="month_number", values="retention_rate"
    ).reset_index()
    retention_matrix.columns = [
        "cohort_month"
        if column == "cohort_month"
        else f"month_{int(column)}"
        for column in retention_matrix.columns
    ]

    customer_output = customer.copy()
    customer_output.insert(
        0, "customer_key", customer_output["customer_id"].map(customer_key)
    )
    customer_output = customer_output.drop(columns=["customer_id"])

    export(cohort, output_dir, "day4_cohort_retention_long.csv")
    export(retention_matrix, output_dir, "day4_cohort_retention_matrix.csv")
    export(curve, output_dir, "day4_weighted_retention_curve.csv")
    export(
        matched_curve,
        output_dir,
        "day4_matched_retention_month_1_to_3.csv",
    )
    export(by_market, output_dir, "day4_repeat_purchase_by_market.csv")
    export(customer_output, output_dir, "day4_customer_purchase_summary.csv")

    retention_months = {}
    for month_number in (1, 2, 3):
        row = curve.loc[curve["month_number"].eq(month_number)].iloc[0]
        retention_months[f"month_{month_number}"] = {
            "observable_cohorts": int(row["observable_cohorts"]),
            "eligible_customers": int(row["eligible_customers"]),
            "retained_customers": int(row["retained_customers"]),
            "weighted_retention_rate": float(row["weighted_retention_rate"]),
        }

    comparable_markets = by_market.loc[
        by_market["has_minimum_30_customers"].eq(1)
    ].sort_values("repeat_purchase_rate", ascending=False)

    summary = {
        "overall_repeat_purchase": {
            "identified_customers": int(overall_row["identified_customers"]),
            "repeat_customers": int(overall_row["repeat_customers"]),
            "repeat_purchase_rate": float(overall_row["repeat_purchase_rate"]),
            "identified_revenue_gbp": float(overall_row["identified_revenue_gbp"]),
            "repeat_customer_revenue_gbp": float(
                overall_row["repeat_customer_revenue_gbp"]
            ),
            "repeat_customer_revenue_share": float(
                overall_row["repeat_customer_revenue_share"]
            ),
            "definition": "customer has at least two effective invoices in the observed period",
        },
        "weighted_retention": retention_months,
        "matched_retention_month_1_to_3": matched_curve.to_dict(orient="records"),
        "cohort_window": {
            "first_cohort": cohort["cohort_month"].min(),
            "last_complete_cohort": cohort["cohort_month"].max(),
            "last_complete_activity_month": cohort["activity_month"].max(),
            "excluded_partial_month": "2011-12",
        },
        "highest_repeat_rate_markets_minimum_30_customers": comparable_markets.head(
            5
        ).to_dict(orient="records"),
        "checks": {
            "month_zero_retention_is_one": True,
            "retention_rates_are_bounded": True,
            "market_customer_counts_reconcile": True,
            "matched_retention_uses_one_customer_base": True,
            "customer_export_is_anonymized": True,
        },
        "caveats": [
            "Overall repeat purchase is observation-window dependent; recent cohorts have less time to repeat.",
            "Market is assigned from the customer's first effective order.",
            "Retention excludes the partial month 2011-12 from cohort and activity windows.",
            "Small markets should not be ranked without a minimum customer base.",
            "Weighted month-number rates use all observable cohorts at each offset; use the matched month 1-3 table for like-for-like comparison.",
        ],
    }

    with (output_dir / "day4_retention_summary.json").open(
        "w", encoding="utf-8"
    ) as destination:
        json.dump(summary, destination, ensure_ascii=False, indent=2)

    print(matched_curve.to_string(index=False))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
