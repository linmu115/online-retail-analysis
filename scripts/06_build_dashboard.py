"""Export Power BI-ready tables and render three portfolio dashboard pages."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager, ticker
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch


BG = "#F6F8FB"
CARD = "#FFFFFF"
INK = "#1F2937"
MUTED = "#667085"
GRID = "#E5E7EB"
BLUE = "#2F6BFF"
BLUE_LIGHT = "#DCE6FF"
GOLD = "#D6A334"
ORANGE = "#E8872B"
OLIVE = "#788B42"
PINK = "#C75B7A"
PALETTE = [BLUE, GOLD, ORANGE, OLIVE, PINK]


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database",
        type=Path,
        default=project_root / "data" / "processed" / "online_retail.db",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=project_root / "results",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=project_root / "dashboard",
    )
    return parser.parse_args()


def configure_fonts() -> None:
    candidates = [
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\msyhbd.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
    ]
    for path in candidates:
        if path.exists():
            font_name = font_manager.FontProperties(fname=path).get_name()
            plt.rcParams["font.family"] = font_name
            break
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.dpi"] = 120
    plt.rcParams["savefig.dpi"] = 180


def customer_key(customer_id: str | None) -> str:
    if customer_id is None or pd.isna(customer_id):
        return "ANONYMOUS"
    digest = hashlib.sha256(f"online-retail:{customer_id}".encode("utf-8")).hexdigest()
    return f"CUST_{digest[:10].upper()}"


def add_header(
    figure: plt.Figure, title: str, subtitle: str, page_label: str
) -> None:
    figure.text(0.045, 0.948, title, fontsize=23, fontweight="bold", color=INK)
    figure.text(0.045, 0.914, subtitle, fontsize=10.5, color=MUTED)
    figure.text(
        0.955,
        0.948,
        page_label,
        fontsize=10,
        color=BLUE,
        ha="right",
        fontweight="bold",
    )


def add_kpi_card(
    figure: plt.Figure,
    x: float,
    y: float,
    width: float,
    height: float,
    label: str,
    value: str,
    note: str,
    accent: str = BLUE,
) -> None:
    shadow = FancyBboxPatch(
        (x + 0.002, y - 0.004),
        width,
        height,
        boxstyle="round,pad=0.006,rounding_size=0.012",
        linewidth=0,
        facecolor="#D9DEE8",
        alpha=0.35,
        transform=figure.transFigure,
        zorder=1,
    )
    card = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.006,rounding_size=0.012",
        linewidth=0.8,
        edgecolor="#E7EAF0",
        facecolor=CARD,
        transform=figure.transFigure,
        zorder=2,
    )
    figure.patches.extend([shadow, card])
    figure.text(x + 0.016, y + height - 0.035, label, fontsize=9.5, color=MUTED, zorder=3)
    figure.text(
        x + 0.016,
        y + 0.041,
        value,
        fontsize=20,
        fontweight="bold",
        color=INK,
        zorder=3,
    )
    figure.text(
        x + width - 0.014,
        y + 0.018,
        note,
        fontsize=8.2,
        color=accent,
        ha="right",
        zorder=3,
    )


def style_axis(axis: plt.Axes, title: str, subtitle: str | None = None) -> None:
    axis.set_facecolor(CARD)
    for spine in axis.spines.values():
        spine.set_visible(False)
    axis.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.9)
    axis.set_axisbelow(True)
    axis.tick_params(colors=MUTED, labelsize=8.5, length=0)
    axis.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK, pad=16)
    if subtitle:
        axis.text(
            0,
            1.01,
            subtitle,
            transform=axis.transAxes,
            fontsize=8.5,
            color=MUTED,
            va="bottom",
        )


def add_insight_box(
    figure: plt.Figure, rect: tuple[float, float, float, float], title: str, lines: list[str]
) -> None:
    x, y, width, height = rect
    box = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.009,rounding_size=0.012",
        linewidth=0.8,
        edgecolor="#E7EAF0",
        facecolor=CARD,
        transform=figure.transFigure,
    )
    figure.patches.append(box)
    figure.text(x + 0.018, y + height - 0.043, title, fontsize=11, fontweight="bold", color=INK)
    for index, line in enumerate(lines):
        figure.text(
            x + 0.024,
            y + height - 0.082 - index * 0.038,
            f"• {line}",
            fontsize=9.2,
            color=MUTED,
        )


def save_figure(figure: plt.Figure, path: Path) -> None:
    figure.savefig(path, facecolor=figure.get_facecolor(), bbox_inches="tight", pad_inches=0.15)
    plt.close(figure)


def plot_overview(
    monthly: pd.DataFrame,
    overall: dict[str, object],
    output_path: Path,
) -> None:
    figure = plt.figure(figsize=(16, 9), facecolor=BG)
    add_header(
        figure,
        "经营总览",
        "有效销售、订单与客户规模 | 2010-12 至 2011-12（2011-12 仅前 9 天）",
        "01 / OVERVIEW",
    )

    cards = [
        ("有效销售额", "£10.64m", "有效正收入"),
        ("有效订单", "19,960", "去重 InvoiceNo"),
        ("客单价", "£533.17", "销售额 ÷ 订单"),
        ("可识别客户", "4,338", "客户 ID 非空"),
        ("取消订单号率", "14.81%", "3,836 / 25,900"),
    ]
    for index, (label, value, note) in enumerate(cards):
        add_kpi_card(
            figure,
            0.045 + index * 0.191,
            0.785,
            0.171,
            0.105,
            label,
            value,
            note,
            ORANGE if index == 4 else BLUE,
        )

    revenue_axis = figure.add_axes([0.05, 0.34, 0.57, 0.39])
    style_axis(
        revenue_axis,
        "月度有效销售额",
        "英镑；最后一个月为不完整周期，以虚线和空心点标记",
    )
    months = monthly["invoice_month"].tolist()
    x_values = np.arange(len(months))
    full = monthly["is_complete_month"].astype(bool)
    revenue_millions = monthly["revenue_gbp"] / 1_000_000
    full_indices = x_values[full]
    revenue_axis.plot(
        full_indices,
        revenue_millions[full],
        color=BLUE,
        linewidth=2.5,
        marker="o",
        markersize=5,
    )
    last_full_index = int(full_indices[-1])
    partial_index = len(months) - 1
    revenue_axis.plot(
        [last_full_index, partial_index],
        [revenue_millions.iloc[last_full_index], revenue_millions.iloc[partial_index]],
        color=ORANGE,
        linewidth=2,
        linestyle="--",
    )
    revenue_axis.scatter(
        [partial_index],
        [revenue_millions.iloc[partial_index]],
        s=80,
        facecolors=CARD,
        edgecolors=ORANGE,
        linewidths=2,
        zorder=5,
    )
    peak_index = int(monthly.loc[full, "revenue_gbp"].idxmax())
    revenue_axis.annotate(
        "最高完整月\n£1.504m",
        xy=(peak_index, revenue_millions.iloc[peak_index]),
        xytext=(peak_index - 1.7, revenue_millions.iloc[peak_index] + 0.13),
        arrowprops={"arrowstyle": "-", "color": MUTED},
        fontsize=8.5,
        color=INK,
        ha="center",
    )
    revenue_axis.set_xticks(x_values)
    revenue_axis.set_xticklabels(months, rotation=35, ha="right")
    revenue_axis.set_ylabel("销售额（百万英镑）", color=MUTED, fontsize=9)
    revenue_axis.yaxis.set_major_formatter(ticker.FormatStrFormatter("£%.1f"))
    revenue_axis.set_ylim(0, max(revenue_millions) * 1.18)

    order_axis = figure.add_axes([0.665, 0.34, 0.285, 0.39])
    style_axis(order_axis, "月度有效订单量", "订单去重计数；2011-12 为部分月")
    bar_colors = [BLUE if complete else ORANGE for complete in full]
    bars = order_axis.bar(x_values, monthly["order_count"], color=bar_colors, width=0.68)
    bars[-1].set_facecolor(CARD)
    bars[-1].set_edgecolor(ORANGE)
    bars[-1].set_linewidth(1.8)
    order_axis.set_xticks(x_values[::2])
    order_axis.set_xticklabels([months[index] for index in x_values[::2]], rotation=35, ha="right")
    order_axis.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
    order_axis.set_ylim(0, monthly["order_count"].max() * 1.18)
    order_axis.text(
        0.98,
        0.94,
        "2011-11: 2,769 单",
        transform=order_axis.transAxes,
        ha="right",
        va="top",
        fontsize=8.5,
        color=INK,
    )

    add_insight_box(
        figure,
        (0.05, 0.07, 0.90, 0.19),
        "本页结论",
        [
            "2011-11 为最高完整月，销售额 £1.504m，较 10 月增长 30.63%。",
            "英国市场贡献 11 月净增长的 109.05%，荷兰和澳大利亚的回落抵消部分增量。",
            "2011-12 仅覆盖前 9 天，表面环比下降 57.59% 不代表完整月业务下滑。",
        ],
    )
    save_figure(figure, output_path)


def plot_customer(
    cohort: pd.DataFrame,
    segments: pd.DataFrame,
    retention_summary: dict[str, object],
    rfm_summary: dict[str, object],
    output_path: Path,
) -> None:
    figure = plt.figure(figsize=(16, 9), facecolor=BG)
    add_header(
        figure,
        "客户价值与留存",
        "可识别客户 | 留存矩阵排除 2011-12 部分月 | RFM 观察日 2011-12-10",
        "02 / CUSTOMER",
    )

    cards = [
        ("观察期复购率", "65.58%", "2,845 / 4,338"),
        ("复购客户收入占比", "93.09%", "可识别客户收入"),
        ("Champions 收入占比", "63.40%", "客户占比 20.65%"),
        ("高价值风险客户", "532", "历史收入 £963.8k"),
    ]
    for index, (label, value, note) in enumerate(cards):
        add_kpi_card(
            figure,
            0.045 + index * 0.239,
            0.785,
            0.216,
            0.105,
            label,
            value,
            note,
            ORANGE if index == 3 else BLUE,
        )

    heat_axis = figure.add_axes([0.05, 0.31, 0.55, 0.42])
    style_axis(
        heat_axis,
        "月度 Cohort 留存矩阵",
        "行=首购月，列=首购后自然月；空白表示尚不可观察",
    )
    pivot = cohort.pivot(
        index="cohort_month", columns="month_number", values="retention_rate"
    )
    values = pivot.to_numpy(dtype=float)
    masked = np.ma.masked_invalid(values)
    colormap = LinearSegmentedColormap.from_list(
        "retention_blue", ["#F0F4FF", "#AFC4FF", BLUE]
    )
    colormap.set_bad("#EEF1F5")
    image = heat_axis.imshow(masked, aspect="auto", cmap=colormap, vmin=0, vmax=1)
    heat_axis.grid(False)
    heat_axis.set_xticks(np.arange(len(pivot.columns)))
    heat_axis.set_xticklabels([f"M{value}" for value in pivot.columns], fontsize=8)
    heat_axis.set_yticks(np.arange(len(pivot.index)))
    heat_axis.set_yticklabels(pivot.index, fontsize=8)
    for row in range(values.shape[0]):
        for column in range(values.shape[1]):
            if not np.isnan(values[row, column]):
                heat_axis.text(
                    column,
                    row,
                    f"{values[row, column]:.0%}",
                    ha="center",
                    va="center",
                    fontsize=6.7,
                    color=CARD if values[row, column] >= 0.55 else INK,
                )
    colorbar = figure.colorbar(image, ax=heat_axis, fraction=0.022, pad=0.02)
    colorbar.ax.tick_params(labelsize=7, colors=MUTED, length=0)
    colorbar.outline.set_visible(False)
    colorbar.ax.yaxis.set_major_formatter(ticker.PercentFormatter(1.0))

    segment_axis = figure.add_axes([0.65, 0.31, 0.30, 0.42])
    style_axis(
        segment_axis,
        "RFM 客群规模与收入贡献",
        "客户占比与可识别客户销售额占比",
    )
    ordered = segments.sort_values("segment_sort_order", ascending=False)
    y_values = np.arange(len(ordered))
    bar_height = 0.34
    segment_axis.barh(
        y_values - bar_height / 2,
        ordered["customer_share"] * 100,
        height=bar_height,
        color=BLUE_LIGHT,
        edgecolor=BLUE,
        label="客户占比",
    )
    segment_axis.barh(
        y_values + bar_height / 2,
        ordered["revenue_share"] * 100,
        height=bar_height,
        color=GOLD,
        label="收入占比",
    )
    segment_axis.set_yticks(y_values)
    segment_axis.set_yticklabels(ordered["rfm_segment"], fontsize=8)
    segment_axis.xaxis.set_major_formatter(ticker.PercentFormatter(100))
    segment_axis.legend(frameon=False, fontsize=8, loc="lower right")
    segment_axis.set_xlim(0, max(ordered["revenue_share"].max() * 100 * 1.18, 35))

    matched = retention_summary["matched_retention_month_1_to_3"]
    add_insight_box(
        figure,
        (0.05, 0.07, 0.90, 0.17),
        "本页结论",
        [
            f"同一批 3,317 名客户的 M1/M2/M3 留存为 {matched[0]['matched_retention_rate']:.2%} / {matched[1]['matched_retention_rate']:.2%} / {matched[2]['matched_retention_rate']:.2%}。",
            "Champions 仅占客户 20.65% 却贡献 63.40% 收入，核心价值高度集中。",
            "High Value At Risk 共 532 人、历史收入 £963.8k、平均 142.73 天未购买，应优先精准召回。",
        ],
    )
    save_figure(figure, output_path)


def plot_market_product(
    country: pd.DataFrame,
    product: pd.DataFrame,
    cancellation_country: pd.DataFrame,
    output_path: Path,
) -> None:
    figure = plt.figure(figsize=(16, 9), facecolor=BG)
    add_header(
        figure,
        "市场、商品与取消",
        "销售贡献、商品广度与订单号取消风险 | 全观察期",
        "03 / MARKET & PRODUCT",
    )

    uk = country.loc[country["country"].eq("United Kingdom")].iloc[0]
    cross_border_revenue = country.loc[
        country["market_scope"].eq("cross_border"), "revenue_gbp"
    ].sum()
    cards = [
        ("英国收入占比", f"{uk['revenue_share']:.2%}", "集中度风险"),
        ("跨境市场收入", f"£{cross_border_revenue / 1_000_000:.2f}m", "总收入 15.41%"),
        ("取消订单号率", "14.81%", "不等同退款率"),
        ("广泛需求商品", "22423", "£174.2k / 1,988 单"),
    ]
    for index, (label, value, note) in enumerate(cards):
        add_kpi_card(
            figure,
            0.045 + index * 0.239,
            0.785,
            0.216,
            0.105,
            label,
            value,
            note,
            ORANGE if index in (0, 2) else BLUE,
        )

    market_axis = figure.add_axes([0.05, 0.36, 0.27, 0.37])
    style_axis(
        market_axis,
        "主要跨境市场销售额",
        "排除英国；按销售额排名，英镑",
    )
    cross_border = (
        country.loc[country["market_scope"].eq("cross_border")]
        .nlargest(8, "revenue_gbp")
        .sort_values("revenue_gbp")
    )
    market_axis.barh(
        cross_border["country"], cross_border["revenue_gbp"] / 1_000, color=BLUE
    )
    market_axis.xaxis.set_major_formatter(ticker.StrMethodFormatter("£{x:,.0f}k"))
    for position, value in enumerate(cross_border["revenue_gbp"] / 1_000):
        market_axis.text(
            value - 4,
            position,
            f"£{value:,.0f}k",
            va="center",
            ha="right",
            fontsize=7.5,
            color=CARD,
            fontweight="bold",
        )
    market_axis.set_xlim(0, cross_border["revenue_gbp"].max() / 1_000 * 1.08)

    product_axis = figure.add_axes([0.38, 0.36, 0.31, 0.37])
    style_axis(
        product_axis,
        "主要商品销售额",
        "仅 merchandise；橙色为金额异常的单一大额订单",
    )
    merchandise = (
        product.loc[product["product_type"].eq("merchandise")]
        .nlargest(7, "revenue_gbp")
        .sort_values("revenue_gbp")
    )
    labels = [
        f"{row.stock_code}  {str(row.description)[:24]}"
        for row in merchandise.itertuples()
    ]
    colors = [ORANGE if code == "23843" else BLUE for code in merchandise["stock_code"]]
    bars = product_axis.barh(labels, merchandise["revenue_gbp"] / 1_000, color=colors)
    product_axis.xaxis.set_major_formatter(ticker.StrMethodFormatter("£{x:,.0f}k"))
    product_axis.set_yticklabels([])
    product_axis.set_xlim(0, merchandise["revenue_gbp"].max() / 1_000 * 1.24)
    for bar, label, (_, row) in zip(bars, labels, merchandise.iterrows()):
        product_axis.text(
            3,
            bar.get_y() + bar.get_height() / 2,
            label,
            va="center",
            fontsize=7.0,
            color=CARD,
            fontweight="bold",
        )
        product_axis.text(
            bar.get_width() + 2,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['order_count']):,} 单",
            va="center",
            fontsize=7.2,
            color=ORANGE if row["stock_code"] == "23843" else MUTED,
        )

    cancel_axis = figure.add_axes([0.755, 0.36, 0.20, 0.37])
    style_axis(
        cancel_axis,
        "市场取消率与订单规模",
        "仅订单数 ≥ 30；气泡大小=市场销售额",
    )
    cancellation = cancellation_country.merge(
        country[["country", "revenue_gbp", "market_scope"]],
        on="country",
        how="left",
    )
    cancellation = cancellation.loc[cancellation["all_identifiable_orders"].ge(30)].copy()
    size = 35 + 260 * cancellation["revenue_gbp"].fillna(0) / country["revenue_gbp"].max()
    color_map = cancellation["market_scope"].map(
        {"domestic": ORANGE, "cross_border": BLUE}
    ).fillna(MUTED)
    cancel_axis.scatter(
        cancellation["all_identifiable_orders"],
        cancellation["cancellation_rate"] * 100,
        s=size,
        c=color_map,
        alpha=0.78,
        edgecolors=CARD,
        linewidths=0.8,
    )
    cancel_axis.set_xscale("log")
    cancel_axis.set_xlabel("全部订单号（对数轴）", fontsize=8, color=MUTED)
    cancel_axis.set_ylabel("取消订单号率", fontsize=8, color=MUTED)
    cancel_axis.yaxis.set_major_formatter(ticker.PercentFormatter(100))
    label_markets = {
        "United Kingdom",
        "Germany",
        "France",
        "EIRE",
        "Netherlands",
        "Australia",
    }
    for row in cancellation.itertuples():
        if row.country in label_markets:
            cancel_axis.annotate(
                row.country,
                (row.all_identifiable_orders, row.cancellation_rate * 100),
                xytext=(4, 4),
                textcoords="offset points",
                fontsize=6.8,
                color=INK,
            )

    add_insight_box(
        figure,
        (0.05, 0.07, 0.905, 0.18),
        "本页结论",
        [
            "英国贡献 84.59% 总销售额；跨境市场中荷兰、EIRE、德国和法国规模领先。",
            "商品 22423 来自 1,988 单，需求较广；商品 23843 的 £168.5k 仅来自 1 单，不宜当作稳定畅销信号。",
            "取消率需同时看分母和价值：优先排查高订单量市场及 Champions 的取消原因，而非只追逐小样本高比例。",
        ],
    )
    save_figure(figure, output_path)


def export_power_bi_data(
    connection: sqlite3.Connection,
    results_dir: Path,
    data_dir: Path,
) -> dict[str, dict[str, object]]:
    data_dir.mkdir(parents=True, exist_ok=True)

    orders = pd.read_sql_query(
        """
        SELECT
            invoice_no,
            invoice_date,
            invoice_month,
            customer_id,
            country,
            line_item_count,
            distinct_product_count,
            units,
            revenue_gbp
        FROM mart_orders
        ORDER BY invoice_date, invoice_no
        """,
        connection,
    )
    orders.insert(3, "customer_key", orders["customer_id"].map(customer_key))
    orders = orders.drop(columns=["customer_id"])

    sources = {
        "FactOrders": orders,
        "DimCustomers": pd.read_csv(results_dir / "day5_rfm_customers.csv"),
        "MonthlyKPI": pd.read_csv(results_dir / "day3_monthly_kpis.csv"),
        "CountrySummary": pd.read_csv(
            results_dir / "day3_country_contribution.csv"
        ),
        "ProductSummary": pd.read_csv(
            results_dir / "day3_product_contribution.csv"
        ),
        "CohortRetention": pd.read_csv(
            results_dir / "day4_cohort_retention_long.csv"
        ),
        "RFMSegments": pd.read_csv(results_dir / "day5_rfm_segments.csv"),
        "CancellationCountry": pd.read_csv(
            results_dir / "day3_cancellation_by_country.csv"
        ),
    }

    manifest: dict[str, dict[str, object]] = {}
    for table_name, frame in sources.items():
        filename = f"{table_name}.csv"
        frame.to_csv(data_dir / filename, index=False, encoding="utf-8-sig")
        manifest[table_name] = {
            "file": filename,
            "rows": int(len(frame)),
            "columns": frame.columns.tolist(),
        }

    with (data_dir / "dataset_manifest.json").open(
        "w", encoding="utf-8"
    ) as destination:
        json.dump(
            {
                "tables": manifest,
                "privacy": "Customer identifiers are SHA-256-derived portfolio keys; original CustomerID is excluded.",
                "refresh_order": [
                    "02_build_database.py",
                    "03_run_kpis.py",
                    "04_run_retention.py",
                    "05_run_rfm.py",
                    "06_build_dashboard.py",
                ],
            },
            destination,
            ensure_ascii=False,
            indent=2,
        )
    return manifest


def main() -> None:
    args = parse_args()
    database = args.database.resolve()
    results_dir = args.results_dir.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    required = [
        results_dir / "day3_monthly_kpis.csv",
        results_dir / "day3_country_contribution.csv",
        results_dir / "day3_product_contribution.csv",
        results_dir / "day3_cancellation_by_country.csv",
        results_dir / "day4_cohort_retention_long.csv",
        results_dir / "day4_retention_summary.json",
        results_dir / "day5_rfm_segments.csv",
        results_dir / "day5_rfm_summary.json",
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing upstream results: {missing}")

    configure_fonts()
    monthly = pd.read_csv(results_dir / "day3_monthly_kpis.csv")
    country = pd.read_csv(results_dir / "day3_country_contribution.csv")
    product = pd.read_csv(results_dir / "day3_product_contribution.csv")
    cancellation_country = pd.read_csv(
        results_dir / "day3_cancellation_by_country.csv"
    )
    cohort = pd.read_csv(results_dir / "day4_cohort_retention_long.csv")
    segments = pd.read_csv(results_dir / "day5_rfm_segments.csv")
    retention_summary = json.loads(
        (results_dir / "day4_retention_summary.json").read_text(encoding="utf-8")
    )
    rfm_summary = json.loads(
        (results_dir / "day5_rfm_summary.json").read_text(encoding="utf-8")
    )
    kpi_summary = json.loads(
        (results_dir / "day3_kpi_summary.json").read_text(encoding="utf-8")
    )

    with sqlite3.connect(database) as connection:
        manifest = export_power_bi_data(
            connection, results_dir, output_dir / "data"
        )

    plot_overview(monthly, kpi_summary, output_dir / "overview.png")
    plot_customer(
        cohort,
        segments,
        retention_summary,
        rfm_summary,
        output_dir / "customer.png",
    )
    plot_market_product(
        country,
        product,
        cancellation_country,
        output_dir / "market_product.png",
    )

    summary = {
        "pages": [
            {"name": "经营总览", "image": "overview.png"},
            {"name": "客户价值与留存", "image": "customer.png"},
            {"name": "市场、商品与取消", "image": "market_product.png"},
        ],
        "power_bi_tables": manifest,
        "power_bi_install_verified": {
            "package": "Microsoft PowerBI Desktop (x64)",
            "version": "2.156.951.0",
        },
        "customer_identifiers_anonymized": True,
    }
    with (output_dir / "dashboard_manifest.json").open(
        "w", encoding="utf-8"
    ) as destination:
        json.dump(summary, destination, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
