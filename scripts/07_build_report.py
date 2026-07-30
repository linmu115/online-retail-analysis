"""Build the one-page executive summary PDF and supporting chart image."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager, ticker
from pypdf import PdfReader
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


BG = HexColor("#F6F8FB")
CARD = HexColor("#FFFFFF")
INK = HexColor("#1F2937")
MUTED = HexColor("#667085")
GRID = HexColor("#E5E7EB")
BLUE = HexColor("#2F6BFF")
BLUE_LIGHT = HexColor("#DCE6FF")
GOLD = HexColor("#D6A334")
ORANGE = HexColor("#E8872B")


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=project_root / "report" / "executive_summary.pdf",
    )
    return parser.parse_args()


def configure_fonts() -> tuple[str, str]:
    regular = Path(r"C:\Windows\Fonts\msyh.ttc")
    bold = Path(r"C:\Windows\Fonts\msyhbd.ttc")
    try:
        pdfmetrics.registerFont(
            TTFont("PortfolioSans", str(regular), subfontIndex=0)
        )
        pdfmetrics.registerFont(
            TTFont("PortfolioSansBold", str(bold), subfontIndex=0)
        )
        matplotlib_name = font_manager.FontProperties(fname=regular).get_name()
        plt.rcParams["font.family"] = matplotlib_name
        return "PortfolioSans", "PortfolioSansBold"
    except Exception:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
        return "STSong-Light", "STSong-Light"


def build_chart(
    results_dir: Path, output_path: Path
) -> None:
    monthly = pd.read_csv(results_dir / "day3_monthly_kpis.csv")
    segments = pd.read_csv(results_dir / "day5_rfm_segments.csv")

    figure, axes = plt.subplots(1, 2, figsize=(9.5, 3.25), facecolor="white")
    for axis in axes:
        axis.set_facecolor("white")
        axis.grid(axis="y", color="#E5E7EB", linewidth=0.8)
        axis.set_axisbelow(True)
        axis.spines[["top", "right", "left"]].set_visible(False)
        axis.tick_params(length=0, labelsize=7.5, colors="#667085")

    complete = monthly["is_complete_month"].astype(bool)
    x_values = np.arange(len(monthly))
    revenue = monthly["revenue_gbp"] / 1_000_000
    complete_x = x_values[complete]
    axes[0].plot(
        complete_x,
        revenue[complete],
        color="#2F6BFF",
        linewidth=2.4,
        marker="o",
        markersize=4,
    )
    axes[0].plot(
        x_values[-2:],
        revenue.iloc[-2:],
        color="#E8872B",
        linestyle="--",
        linewidth=2,
        marker="o",
        markersize=4,
    )
    axes[0].set_title(
        "月度有效销售额",
        loc="left",
        fontsize=11,
        fontweight="bold",
        color="#1F2937",
    )
    axes[0].text(
        0,
        1.01,
        "百万英镑；2011-12 为部分月",
        transform=axes[0].transAxes,
        fontsize=7,
        color="#667085",
    )
    axes[0].set_xticks(x_values[::2])
    axes[0].set_xticklabels(monthly["invoice_month"].iloc[::2], rotation=35, ha="right")
    axes[0].yaxis.set_major_formatter(ticker.StrMethodFormatter("£{x:.1f}"))
    axes[0].set_ylim(0, revenue.max() * 1.18)

    ordered = segments.sort_values("segment_sort_order", ascending=False)
    y_values = np.arange(len(ordered))
    axes[1].barh(
        y_values - 0.17,
        ordered["customer_share"] * 100,
        height=0.32,
        color="#DCE6FF",
        edgecolor="#2F6BFF",
        label="客户占比",
    )
    axes[1].barh(
        y_values + 0.17,
        ordered["revenue_share"] * 100,
        height=0.32,
        color="#D6A334",
        label="收入占比",
    )
    axes[1].set_yticks(y_values)
    axes[1].set_yticklabels(ordered["rfm_segment"], fontsize=7)
    axes[1].xaxis.set_major_formatter(ticker.PercentFormatter(100))
    axes[1].set_title(
        "RFM 客群规模与收入贡献",
        loc="left",
        fontsize=11,
        fontweight="bold",
        color="#1F2937",
    )
    axes[1].legend(frameon=False, fontsize=7, loc="lower right")
    axes[1].set_xlim(0, 72)

    plt.tight_layout(pad=1.2, w_pad=2.4)
    figure.savefig(output_path, dpi=220, facecolor="white", bbox_inches="tight")
    plt.close(figure)


def draw_paragraph(
    pdf: canvas.Canvas,
    html: str,
    x: float,
    y_top: float,
    width: float,
    style: ParagraphStyle,
) -> float:
    paragraph = Paragraph(html, style)
    _, height = paragraph.wrap(width, 500)
    paragraph.drawOn(pdf, x, y_top - height)
    return y_top - height


def draw_kpi_card(
    pdf: canvas.Canvas,
    x: float,
    y: float,
    width: float,
    height: float,
    label: str,
    value: str,
    note: str,
    font_regular: str,
    font_bold: str,
    accent: HexColor = BLUE,
) -> None:
    pdf.setFillColor(HexColor("#D9DEE8"))
    pdf.roundRect(x + 1.5, y - 2, width, height, 8, stroke=0, fill=1)
    pdf.setFillColor(CARD)
    pdf.setStrokeColor(GRID)
    pdf.setLineWidth(0.7)
    pdf.roundRect(x, y, width, height, 8, stroke=1, fill=1)
    pdf.setFillColor(MUTED)
    pdf.setFont(font_regular, 7.8)
    pdf.drawString(x + 10, y + height - 17, label)
    pdf.setFillColor(INK)
    pdf.setFont(font_bold, 16)
    pdf.drawString(x + 10, y + 24, value)
    pdf.setFillColor(accent)
    pdf.setFont(font_regular, 6.8)
    pdf.drawRightString(x + width - 9, y + 9, note)


def build_pdf(
    project_root: Path,
    chart_path: Path,
    output_path: Path,
    font_regular: str,
    font_bold: str,
) -> None:
    width, height = landscape(A4)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(output_path), pagesize=(width, height))
    pdf.setTitle("跨境电商用户价值与复购分析 - 一页结论")
    pdf.setAuthor("Portfolio Analysis")
    pdf.setSubject("UCI Online Retail SQL/Python/Power BI Portfolio")

    pdf.setFillColor(BG)
    pdf.rect(0, 0, width, height, stroke=0, fill=1)

    pdf.setFillColor(INK)
    pdf.setFont(font_bold, 23)
    pdf.drawString(34, height - 42, "跨境电商用户价值与复购分析")
    pdf.setFillColor(MUTED)
    pdf.setFont(font_regular, 8.5)
    pdf.drawString(
        35,
        height - 60,
        "UCI Online Retail | 541,909 条交易明细 | SQLite + SQL + Python + Power BI 交付材料",
    )
    pdf.setFillColor(BLUE)
    pdf.setFont(font_bold, 8)
    pdf.drawRightString(width - 34, height - 42, "EXECUTIVE SUMMARY")

    card_y = height - 135
    card_width = 145
    cards = [
        ("有效销售额", "£10.64m", "524,878 条有效明细", BLUE),
        ("有效订单", "19,960", "客单价 £533.17", BLUE),
        ("观察期复购率", "65.58%", "复购收入占比 93.09%", BLUE),
        ("Champions 收入占比", "63.40%", "客户占比 20.65%", GOLD),
        ("取消订单号率", "14.81%", "不等同退款率", ORANGE),
    ]
    for index, (label, value, note, accent) in enumerate(cards):
        draw_kpi_card(
            pdf,
            35 + index * 154,
            card_y,
            card_width,
            61,
            label,
            value,
            note,
            font_regular,
            font_bold,
            accent,
        )

    section_style = ParagraphStyle(
        "Section",
        fontName=font_bold,
        fontSize=12,
        leading=15,
        textColor=INK,
        alignment=TA_LEFT,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "Body",
        fontName=font_regular,
        fontSize=8.3,
        leading=12.4,
        textColor=MUTED,
        alignment=TA_LEFT,
    )
    bullet_style = ParagraphStyle(
        "Bullet",
        fontName=font_regular,
        fontSize=8.1,
        leading=12.2,
        textColor=MUTED,
        leftIndent=10,
        firstLineIndent=-8,
        bulletIndent=0,
        spaceAfter=5,
    )

    left_x = 38
    left_width = 355
    left_top = card_y - 18
    left_top = draw_paragraph(
        pdf, "三项关键发现", left_x, left_top, left_width, section_style
    )
    findings = [
        "<b>1. 收入集中：</b>英国贡献 84.59% 总销售额；Champions 仅占客户 20.65%，却贡献可识别客户收入 63.40%。",
        "<b>2. 复购决定收入：</b>复购客户贡献可识别客户收入 93.09%；同 cohort 的 M1/M2/M3 留存仅 23.64% / 24.45% / 26.92%。",
        "<b>3. 广度比总额更可靠：</b>商品 22423 的 £174.2k 来自 1,988 单；商品 23843 的 £168.5k 只来自 1 单。",
    ]
    for finding in findings:
        left_top = draw_paragraph(
            pdf, "• " + finding, left_x, left_top - 5, left_width, bullet_style
        )

    left_top -= 5
    left_top = draw_paragraph(
        pdf, "优先建议", left_x, left_top, left_width, section_style
    )
    recommendations = [
        "<b>精准召回：</b>优先触达 532 名 High Value At Risk；其历史收入 £963.8k、平均 142.73 天未购买。",
        "<b>经营首购窗口：</b>围绕 M1-M3 对 474 名 Potential 和 230 名 New Customers 建立生命周期触达。",
        "<b>保护核心客户：</b>排查 Champions 17.37% 的客户订单取消率，并用订单数、客户数约束商品畅销判断。",
    ]
    for recommendation in recommendations:
        left_top = draw_paragraph(
            pdf, "• " + recommendation, left_x, left_top - 5, left_width, bullet_style
        )

    chart_x = 416
    chart_y = 222
    chart_width = 390
    chart_height = 202
    pdf.setFillColor(CARD)
    pdf.setStrokeColor(GRID)
    pdf.roundRect(chart_x - 7, chart_y - 8, chart_width + 14, chart_height + 26, 8, stroke=1, fill=1)
    pdf.drawImage(
        ImageReader(str(chart_path)),
        chart_x,
        chart_y,
        width=chart_width,
        height=chart_height,
        preserveAspectRatio=True,
        anchor="c",
        mask="auto",
    )

    right_top = 195
    right_x = 416
    right_width = 390
    right_top = draw_paragraph(
        pdf, "方法与决策边界", right_x, right_top, right_width, section_style
    )
    boundary_text = (
        "有效销售排除完全重复、取消、非正数量和非正单价；匿名订单进入销售 KPI，"
        "但不进入客户分析。2011-12 仅覆盖前 9 天，不与完整月直接环比。"
        "数据缺少成本、利润、流量、广告和履约状态，因此不计算利润率、转化率或 ROI，"
        "也不把描述性相关解释为因果。"
    )
    draw_paragraph(pdf, boundary_text, right_x, right_top - 4, right_width, body_style)

    pdf.setStrokeColor(GRID)
    pdf.line(35, 30, width - 35, 30)
    pdf.setFillColor(MUTED)
    pdf.setFont(font_regular, 6.8)
    pdf.drawString(
        35,
        17,
        "来源：UCI Online Retail (CC BY 4.0) | 时间范围：2010-12-01 至 2011-12-09 | 金额：英镑",
    )
    pdf.drawRightString(
        width - 35,
        17,
        "SQL、Jupyter、结果表与三页看板均可在仓库复现",
    )

    pdf.showPage()
    pdf.save()

    reader = PdfReader(str(output_path))
    if len(reader.pages) != 1:
        raise AssertionError(f"Expected one page, got {len(reader.pages)}")


def main() -> None:
    args = parse_args()
    project_root = Path(__file__).resolve().parents[1]
    output_path = args.output.resolve()
    chart_path = output_path.parent / "executive_summary_charts.png"
    font_regular, font_bold = configure_fonts()
    build_chart(project_root / "results", chart_path)
    build_pdf(
        project_root,
        chart_path,
        output_path,
        font_regular,
        font_bold,
    )
    print(f"Created one-page PDF: {output_path.relative_to(project_root)}")


if __name__ == "__main__":
    main()
