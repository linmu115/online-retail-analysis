"""Run Day 5 RFM scoring, segmentation, and segment comparison."""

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
            (project_root / "sql" / "05_rfm.sql").read_text(encoding="utf-8")
        )
        customer = pd.read_sql_query(
            """
            SELECT *
            FROM mart_rfm_customer
            ORDER BY monetary_gbp DESC
            """,
            connection,
        )
        segment = pd.read_sql_query(
            """
            SELECT *
            FROM mart_rfm_segment_summary
            ORDER BY segment_sort_order
            """,
            connection,
        )

    if customer["customer_id"].nunique() != len(customer):
        raise AssertionError("RFM customer table is not unique by customer_id")
    if not customer[
        ["recency_score", "frequency_score", "monetary_score"]
    ].apply(lambda values: values.between(1, 5)).all().all():
        raise AssertionError("RFM scores outside [1, 5]")
    if segment["customer_count"].sum() != len(customer):
        raise AssertionError("Segment customer counts do not reconcile")
    if abs(segment["revenue_gbp"].sum() - customer["monetary_gbp"].sum()) > 0.05:
        raise AssertionError("Segment revenue does not reconcile")

    customer_output = customer.copy()
    customer_output.insert(
        0, "customer_key", customer_output["customer_id"].map(customer_key)
    )
    customer_output = customer_output.drop(columns=["customer_id"])
    customer_output.to_csv(
        output_dir / "day5_rfm_customers.csv",
        index=False,
        encoding="utf-8-sig",
    )
    segment.to_csv(
        output_dir / "day5_rfm_segments.csv",
        index=False,
        encoding="utf-8-sig",
    )

    champions = segment.loc[segment["rfm_segment"].eq("Champions")].iloc[0]
    at_risk = segment.loc[
        segment["rfm_segment"].eq("High Value At Risk")
    ].iloc[0]
    hibernating = segment.loc[
        segment["rfm_segment"].eq("Hibernating")
    ].iloc[0]
    potential = segment.loc[segment["rfm_segment"].eq("Potential")].iloc[0]

    summary = {
        "snapshot_date": customer["snapshot_date"].iloc[0],
        "identified_customers": int(len(customer)),
        "identified_revenue_gbp": float(customer["monetary_gbp"].sum()),
        "segments": segment.drop(columns=["segment_sort_order"]).to_dict(
            orient="records"
        ),
        "decision_signals": {
            "champions": {
                "customers": int(champions["customer_count"]),
                "customer_share": float(champions["customer_share"]),
                "revenue_gbp": float(champions["revenue_gbp"]),
                "revenue_share": float(champions["revenue_share"]),
            },
            "high_value_at_risk": {
                "customers": int(at_risk["customer_count"]),
                "revenue_gbp": float(at_risk["revenue_gbp"]),
                "average_recency_days": float(at_risk["average_recency_days"]),
            },
            "potential": {
                "customers": int(potential["customer_count"]),
                "revenue_gbp": float(potential["revenue_gbp"]),
            },
            "hibernating": {
                "customers": int(hibernating["customer_count"]),
                "customer_share": float(hibernating["customer_share"]),
                "revenue_gbp": float(hibernating["revenue_gbp"]),
            },
        },
        "scoring": {
            "method": "PERCENT_RANK quintile bands with tied values sharing a percentile",
            "recency": "lower days is better; score 5 is best",
            "frequency": "more effective invoices is better; score 5 is best",
            "monetary": "more effective revenue is better; score 5 is best",
        },
        "checks": {
            "one_row_per_customer": True,
            "every_customer_has_one_segment": True,
            "segment_customer_counts_reconcile": True,
            "segment_revenue_reconciles": True,
            "customer_export_is_anonymized": True,
        },
        "caveats": [
            "RFM describes observed behavior and does not prove future value.",
            "Monetary is sales revenue, not profit or contribution margin.",
            "Snapshot date is one day after the final observed transaction.",
            "Anonymous orders cannot enter RFM.",
        ],
    }

    with (output_dir / "day5_rfm_summary.json").open(
        "w", encoding="utf-8"
    ) as destination:
        json.dump(summary, destination, ensure_ascii=False, indent=2)

    print(segment.to_string(index=False))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
