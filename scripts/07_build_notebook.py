"""Create and execute the reader-facing Jupyter analysis notebook."""

from __future__ import annotations

import argparse
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=project_root / "notebooks" / "data_quality_and_analysis.ipynb",
    )
    parser.add_argument(
        "--no-execute",
        action="store_true",
        help="Create the notebook structure without running the Jupyter kernel.",
    )
    return parser.parse_args()


def build_notebook() -> nbformat.NotebookNode:
    cells = [
        new_markdown_cell(
            """# 跨境电商用户价值与复购分析

## tl;dr

- 541,909 条原始明细经去重、排除取消与非正数量/价格后得到 524,878 条有效明细、19,960 个有效订单，销售额 £10.64m。
- 观察期复购率为 65.58%；同一批具备完整三个月观察窗的客户 M1/M2/M3 留存为 23.64% / 24.45% / 26.92%。
- Champions 占客户 20.65%，贡献可识别客户收入 63.40%；High Value At Risk 共 532 人、历史收入 £963.8k。
- 英国贡献 84.59% 总销售额；2011-12 仅覆盖前 9 天，不与完整月直接环比。
- 建议优先召回高价值风险客户、建立首购后 1-3 个月生命周期触达，并保护 Champions 的取消体验。"""
        ),
        new_markdown_cell(
            """## Context & Methods

围绕“如何识别高价值客户、复购薄弱环节和重点市场”展开。SQLite 保存原始、清洗和汇总层；本 notebook 从已执行的数据库与机器可读结果中复核数据质量、KPI、cohort 和 RFM。

### Key Assumptions

- 有效订单：订单号不以 `C` 开头，明细数量和单价均大于 0，且完全重复明细仅保留一条。
- 匿名订单进入销售 KPI，但不进入客户、留存、复购和 RFM。
- 月份为数据源中的英国本地自然月；2011-12 是只覆盖前 9 天的部分月。
- Monetary 是销售额而非利润；取消订单号率不等同于退款完成率。"""
        ),
        new_code_cell(
            """from pathlib import Path
import json
import sqlite3

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from IPython.display import display
from matplotlib import font_manager, ticker

PROJECT_ROOT = Path.cwd().resolve()
if not (PROJECT_ROOT / "sql").exists():
    candidates = [PROJECT_ROOT.parent, Path("..").resolve()]
    PROJECT_ROOT = next(path for path in candidates if (path / "sql").exists())

DATABASE = PROJECT_ROOT / "data" / "processed" / "online_retail.db"
RESULTS = PROJECT_ROOT / "results"
assert DATABASE.exists(), "请先运行 scripts/02_build_database.py"

for font_path in [
    Path(r"C:\\Windows\\Fonts\\msyh.ttc"),
    Path(r"C:\\Windows\\Fonts\\simhei.ttf"),
]:
    if font_path.exists():
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=font_path).get_name()
        break
plt.rcParams["axes.unicode_minus"] = False
sns.set_theme(style="whitegrid", palette=["#2F6BFF", "#D6A334", "#E8872B"])

print(f"项目目录: {PROJECT_ROOT}")
print(f"数据库: {DATABASE.relative_to(PROJECT_ROOT)}")"""
        ),
        new_markdown_cell("""## Data

### 1. 数据质量与清洗审计"""),
        new_code_cell(
            """profile = json.loads((RESULTS / "day1_dataset_profile.json").read_text(encoding="utf-8"))
with sqlite3.connect(DATABASE) as connection:
    cleaning_audit = pd.read_sql_query(
        "SELECT * FROM audit_cleaning_steps ORDER BY step_order", connection
    )

quality_snapshot = pd.DataFrame(
    {
        "检查项": [
            "原始行数",
            "完全重复行（删除数）",
            "取消订单",
            "缺失客户 ID 行",
            "缺失描述行",
            "日期起点",
            "日期终点",
        ],
        "结果": [
            profile["shape"]["rows"],
            profile["quality"]["exact_duplicate_rows_removed_keep_first"],
            profile["quality"]["cancelled_invoices"],
            profile["quality"]["missing_customer_id_rows"],
            profile["quality"]["missing_description_rows"],
            profile["coverage"]["invoice_date_min"],
            profile["coverage"]["invoice_date_max"],
        ],
    }
)
display(quality_snapshot)
display(cleaning_audit)"""
        ),
        new_markdown_cell("""## Results

### 2. 月度 KPI 与部分月识别"""),
        new_code_cell(
            """with sqlite3.connect(DATABASE) as connection:
    monthly = pd.read_sql_query(
        "SELECT * FROM mart_monthly_kpis ORDER BY invoice_month", connection
    )
    cancellation_monthly = pd.read_sql_query(
        "SELECT * FROM mart_monthly_cancellations ORDER BY invoice_month", connection
    )

monthly["is_complete_month"] = monthly["invoice_month"].ne(monthly["invoice_month"].max())
display(monthly)

fig, axes = plt.subplots(1, 2, figsize=(14, 4.5))
full = monthly["is_complete_month"]
axes[0].plot(
    monthly.loc[full, "invoice_month"],
    monthly.loc[full, "revenue_gbp"] / 1_000_000,
    color="#2F6BFF",
    marker="o",
    linewidth=2.5,
)
axes[0].plot(
    monthly.iloc[-2:]["invoice_month"],
    monthly.iloc[-2:]["revenue_gbp"] / 1_000_000,
    color="#E8872B",
    marker="o",
    linestyle="--",
)
axes[0].set_title("月度有效销售额")
axes[0].set_ylabel("百万英镑")
axes[0].tick_params(axis="x", rotation=45)
axes[0].yaxis.set_major_formatter(ticker.StrMethodFormatter("£{x:.1f}"))

bar_colors = ["#2F6BFF" if value else "#E8872B" for value in full]
axes[1].bar(monthly["invoice_month"], monthly["order_count"], color=bar_colors)
axes[1].set_title("月度有效订单")
axes[1].tick_params(axis="x", rotation=45)
axes[1].yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
fig.suptitle("2011-12 仅覆盖前 9 天，以橙色标记", fontsize=11, color="#667085")
plt.tight_layout()
plt.show()"""
        ),
        new_code_cell(
            """kpi_summary = json.loads((RESULTS / "day3_kpi_summary.json").read_text(encoding="utf-8"))
overall_kpis = pd.DataFrame(
    {
        "指标": ["有效销售额", "有效订单", "客单价", "可识别客户", "取消订单号率"],
        "结果": [
            f"£{kpi_summary['overall']['revenue_gbp']:,.2f}",
            f"{kpi_summary['overall']['effective_orders']:,}",
            f"£{kpi_summary['overall']['average_order_value_gbp']:,.2f}",
            f"{kpi_summary['overall']['identified_customers']:,}",
            f"{kpi_summary['overall']['cancellation_rate']:.2%}",
        ],
    }
)
display(overall_kpis)"""
        ),
        new_markdown_cell("""### 3. Cohort 留存与复购"""),
        new_code_cell(
            """with sqlite3.connect(DATABASE) as connection:
    cohort = pd.read_sql_query(
        "SELECT * FROM mart_cohort_retention ORDER BY cohort_month, month_number",
        connection,
    )
    matched_retention = pd.read_sql_query(
        "SELECT * FROM mart_matched_retention_month_1_to_3 ORDER BY month_number",
        connection,
    )
    repeat_overall = pd.read_sql_query(
        "SELECT * FROM mart_overall_repeat_purchase", connection
    )

cohort_matrix = cohort.pivot(
    index="cohort_month", columns="month_number", values="retention_rate"
)
plt.figure(figsize=(12, 6))
sns.heatmap(
    cohort_matrix,
    cmap=sns.light_palette("#2F6BFF", as_cmap=True),
    vmin=0,
    vmax=1,
    annot=True,
    fmt=".0%",
    linewidths=0.5,
    linecolor="white",
    cbar_kws={"format": ticker.PercentFormatter(1.0)},
)
plt.title("月度 Cohort 留存矩阵（排除 2011-12 部分月）", loc="left")
plt.xlabel("首购后月序")
plt.ylabel("首购月")
plt.show()

display(matched_retention)
display(repeat_overall)"""
        ),
        new_markdown_cell("""### 4. RFM 客群规模与收入贡献"""),
        new_code_cell(
            """with sqlite3.connect(DATABASE) as connection:
    rfm_segments = pd.read_sql_query(
        "SELECT * FROM mart_rfm_segment_summary ORDER BY segment_sort_order",
        connection,
    )

display(
    rfm_segments[
        [
            "rfm_segment",
            "customer_count",
            "customer_share",
            "revenue_gbp",
            "revenue_share",
            "average_recency_days",
            "customer_order_cancellation_rate",
        ]
    ]
)

plot_data = rfm_segments.sort_values("segment_sort_order", ascending=False)
y = np.arange(len(plot_data))
fig, axis = plt.subplots(figsize=(10, 5.5))
axis.barh(y - 0.18, plot_data["customer_share"], height=0.34, color="#DCE6FF", edgecolor="#2F6BFF", label="客户占比")
axis.barh(y + 0.18, plot_data["revenue_share"], height=0.34, color="#D6A334", label="收入占比")
axis.set_yticks(y, plot_data["rfm_segment"])
axis.xaxis.set_major_formatter(ticker.PercentFormatter(1.0))
axis.set_title("RFM 客群：客户占比与收入占比", loc="left")
axis.legend(frameon=False)
plt.tight_layout()
plt.show()"""
        ),
        new_markdown_cell("""### 5. 市场、商品与取消"""),
        new_code_cell(
            """with sqlite3.connect(DATABASE) as connection:
    countries = pd.read_sql_query(
        "SELECT * FROM mart_country_contribution ORDER BY revenue_rank LIMIT 10",
        connection,
    )
    products = pd.read_sql_query(
        '''
        SELECT *
        FROM mart_product_contribution
        WHERE product_type = 'merchandise'
        ORDER BY revenue_gbp DESC
        LIMIT 10
        ''',
        connection,
    )
    cancellation_markets = pd.read_sql_query(
        '''
        SELECT *
        FROM mart_cancellation_by_country
        WHERE all_identifiable_orders >= 30
        ORDER BY cancelled_orders DESC
        ''',
        connection,
    )

display(countries)
display(products)
display(cancellation_markets.head(10))"""
        ),
        new_markdown_cell("""### 6. 关键计算复核"""),
        new_code_cell(
            """checks = {
    "原始行数正确": profile["shape"]["rows"] == 541_909,
    "有效订单正确": int(monthly["order_count"].sum()) == 19_960,
    "月度销售额对账": abs(monthly["revenue_gbp"].sum() - 10_642_110.80) <= 0.05,
    "M0 留存均为 100%": cohort.loc[cohort["month_number"].eq(0), "retention_rate"].eq(1).all(),
    "留存率位于 0-1": cohort["retention_rate"].between(0, 1).all(),
    "RFM 客户数对账": int(rfm_segments["customer_count"].sum()) == 4_338,
    "RFM 收入对账": abs(rfm_segments["revenue_gbp"].sum() - 8_887_208.89) <= 0.05,
}
assert all(checks.values()), checks
pd.Series(checks, name="通过").to_frame()"""
        ),
        new_markdown_cell(
            """## Takeaways

1. **优先精准召回。** 532 名 High Value At Risk 历史收入 £963.8k、平均 142.73 天未购买，比全量触达 1,226 名低价值沉睡客户更可控。
2. **经营首购后窗口。** 同 cohort 的 M1-M3 单月留存只有 23.64%-26.92%，应对 Potential 与 New Customers 设置首购后触达并持续跟踪同口径留存。
3. **保护核心价值。** Champions 贡献 63.40% 可识别客户收入，其客户订单取消率 17.37%，应同时排查高频客户取消体验。
4. **避免被单一大单误导。** 商品 `23843` 的 £168.5k 只来自 1 单；商品策略应结合订单数和客户数判断需求广度。

结果是描述性证据，不支持利润、转化率、ROI 或因果提升结论。"""
        ),
    ]

    return new_notebook(
        cells=cells,
        metadata={
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.11"},
            "project": {
                "title": "跨境电商用户价值与复购分析",
                "source": "UCI Online Retail",
            },
        },
    )


def main() -> None:
    args = parse_args()
    project_root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    notebook = build_notebook()
    nbformat.write(notebook, output)

    if not args.no_execute:
        client = NotebookClient(
            notebook,
            timeout=600,
            kernel_name="python3",
            resources={"metadata": {"path": str(project_root)}},
            allow_errors=False,
        )
        executed = client.execute()
        nbformat.write(executed, output)

    print(
        f"{'Created' if args.no_execute else 'Created and executed'}: "
        f"{output.relative_to(project_root)}"
    )


if __name__ == "__main__":
    main()
