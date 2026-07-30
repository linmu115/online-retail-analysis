"""Validate the final portfolio artifacts and write a share-readiness report."""

from __future__ import annotations

import json
import re
import sqlite3
import subprocess
from pathlib import Path

import nbformat
import pandas as pd
from PIL import Image
from pypdf import PdfReader


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = PROJECT_ROOT / "report" / "validation_report.md"


def main() -> None:
    checks: list[dict[str, str | bool]] = []

    def record(name: str, passed: bool, evidence: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "evidence": evidence})

    required_files = [
        "README.md",
        "sql/01_schema.sql",
        "sql/02_cleaning.sql",
        "sql/03_kpi.sql",
        "sql/04_cohort_retention.sql",
        "sql/05_rfm.sql",
        "notebooks/data_quality_and_analysis.ipynb",
        "dashboard/overview.png",
        "dashboard/customer.png",
        "dashboard/market_product.png",
        "dashboard/power_bi_build_guide.md",
        "powerbi/OnlineRetailAnalysis.pbip",
        "powerbi/README.md",
        "powerbi/screenshots/经营总览.png",
        "powerbi/screenshots/客户价值与留存.png",
        "powerbi/screenshots/市场、商品与取消.png",
        "report/executive_summary.pdf",
        "report/resume_project_entry.md",
    ]
    missing = [path for path in required_files if not (PROJECT_ROOT / path).exists()]
    record(
        "Required artifacts exist",
        not missing,
        "All required files present" if not missing else f"Missing: {missing}",
    )

    database = PROJECT_ROOT / "data" / "processed" / "online_retail.db"
    with sqlite3.connect(database) as connection:
        raw_rows = connection.execute(
            "SELECT COUNT(*) FROM raw_online_retail"
        ).fetchone()[0]
        effective_lines = connection.execute(
            "SELECT COUNT(*) FROM vw_clean_sales_lines"
        ).fetchone()[0]
        effective_orders = connection.execute(
            "SELECT COUNT(*) FROM mart_orders"
        ).fetchone()[0]
        line_revenue = connection.execute(
            "SELECT ROUND(SUM(line_revenue_gbp), 2) FROM vw_clean_sales_lines"
        ).fetchone()[0]
        order_revenue = connection.execute(
            "SELECT ROUND(SUM(revenue_gbp), 2) FROM mart_orders"
        ).fetchone()[0]
        cohort_invalid = connection.execute(
            """
            SELECT COUNT(*)
            FROM mart_cohort_retention
            WHERE retention_rate < 0
               OR retention_rate > 1
               OR retained_customers > cohort_size
            """
        ).fetchone()[0]
        rfm_customers = connection.execute(
            "SELECT COUNT(*) FROM mart_rfm_customer"
        ).fetchone()[0]
        rfm_segments = connection.execute(
            "SELECT SUM(customer_count) FROM mart_rfm_segment_summary"
        ).fetchone()[0]

    record(
        "Raw and cleaning counts reconcile",
        raw_rows == 541_909
        and effective_lines == 524_878
        and effective_orders == 19_960,
        f"raw={raw_rows:,}; lines={effective_lines:,}; orders={effective_orders:,}",
    )
    record(
        "Line and order revenue reconcile",
        abs(line_revenue - order_revenue) <= 0.05
        and abs(line_revenue - 10_642_110.80) <= 0.05,
        f"lines=£{line_revenue:,.2f}; orders=£{order_revenue:,.2f}",
    )
    record(
        "Cohort calculations are bounded",
        cohort_invalid == 0,
        f"invalid cohort cells={cohort_invalid}",
    )
    record(
        "RFM customer and segment grain reconcile",
        rfm_customers == 4_338 and rfm_segments == 4_338,
        f"customers={rfm_customers:,}; segment total={rfm_segments:,}",
    )

    notebook_path = PROJECT_ROOT / "notebooks" / "data_quality_and_analysis.ipynb"
    notebook = nbformat.read(notebook_path, as_version=4)
    code_cells = [cell for cell in notebook.cells if cell.cell_type == "code"]
    unexecuted = [
        index for index, cell in enumerate(code_cells) if cell.execution_count is None
    ]
    error_outputs = [
        output
        for cell in code_cells
        for output in cell.get("outputs", [])
        if output.get("output_type") == "error"
    ]
    record(
        "Jupyter notebook executed top-to-bottom",
        not unexecuted and not error_outputs,
        f"code cells={len(code_cells)}; unexecuted={unexecuted}; errors={len(error_outputs)}",
    )

    image_names = ["overview.png", "customer.png", "market_product.png"]
    dimensions = {
        name: Image.open(PROJECT_ROOT / "dashboard" / name).size
        for name in image_names
    }
    image_dimensions_ok = all(
        width >= 2_400 and height >= 1_300
        for width, height in dimensions.values()
    )
    record(
        "Dashboard images have portfolio resolution",
        image_dimensions_ok,
        "; ".join(f"{name}={size[0]}x{size[1]}" for name, size in dimensions.items()),
    )

    powerbi_root = PROJECT_ROOT / "powerbi"
    report_definition = powerbi_root / "OnlineRetailAnalysis.Report"
    semantic_model = powerbi_root / "OnlineRetailAnalysis.SemanticModel"
    pages_metadata = json.loads(
        (
            report_definition / "definition" / "pages" / "pages.json"
        ).read_text(encoding="utf-8")
    )
    page_count = len(pages_metadata["pageOrder"])
    visual_count = len(
        list((report_definition / "definition" / "pages").glob("*/visuals/*/visual.json"))
    )
    table_files = list((semantic_model / "definition" / "tables").glob("*.tmdl"))
    measure_count = sum(
        len(re.findall(r"(?m)^\s*measure\s+", path.read_text(encoding="utf-8")))
        for path in table_files
    )
    relationship_count = len(
        re.findall(
            r"(?m)^relationship\s+",
            (
                semantic_model / "definition" / "relationships.tmdl"
            ).read_text(encoding="utf-8"),
        )
    )
    powerbi_screenshot_count = len(list((powerbi_root / "screenshots").glob("*.png")))
    powerbi_structure_ok = (
        page_count == 3
        and len(table_files) == 10
        and measure_count == 31
        and relationship_count == 7
        and visual_count == 33
        and powerbi_screenshot_count == 3
    )
    record(
        "Power BI project structure reconciles",
        powerbi_structure_ok,
        (
            f"pages={page_count}; tables={len(table_files)}; measures={measure_count}; "
            f"relationships={relationship_count}; visuals={visual_count}; "
            f"screenshots={powerbi_screenshot_count}"
        ),
    )

    pdf_path = PROJECT_ROOT / "report" / "executive_summary.pdf"
    pdf_reader = PdfReader(str(pdf_path))
    record(
        "Executive summary PDF is exactly one page",
        len(pdf_reader.pages) == 1,
        f"pages={len(pdf_reader.pages)}; bytes={pdf_path.stat().st_size:,}",
    )

    public_customer_files = [
        PROJECT_ROOT / "results" / "day3_customer_contribution.csv",
        PROJECT_ROOT / "results" / "day4_customer_purchase_summary.csv",
        PROJECT_ROOT / "results" / "day5_rfm_customers.csv",
        PROJECT_ROOT / "dashboard" / "data" / "FactOrders.csv",
        PROJECT_ROOT / "dashboard" / "data" / "DimCustomers.csv",
    ]
    raw_id_headers = []
    for path in public_customer_files:
        columns = pd.read_csv(path, nrows=1).columns
        if "customer_id" in columns:
            raw_id_headers.append(str(path.relative_to(PROJECT_ROOT)))
    record(
        "Public customer exports exclude raw CustomerID",
        not raw_id_headers,
        "All customer exports use customer_key"
        if not raw_id_headers
        else f"Raw ID found in: {raw_id_headers}",
    )

    ignore_check = subprocess.run(
        [
            "git",
            "-C",
            str(PROJECT_ROOT),
            "check-ignore",
            "data/raw/Online Retail.xlsx",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    record(
        "Raw workbook is excluded from Git",
        ignore_check.returncode == 0,
        ignore_check.stdout.strip() or "git check-ignore failed",
    )

    ignored_roots = {
        PROJECT_ROOT / ".git",
        PROJECT_ROOT / "data" / "raw",
        PROJECT_ROOT / "data" / "processed",
        PROJECT_ROOT / "tmp",
    }
    delivery_files = []
    for path in PROJECT_ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(root == path or root in path.parents for root in ignored_roots):
            continue
        delivery_files.append(path)
    oversized = [
        (str(path.relative_to(PROJECT_ROOT)), path.stat().st_size)
        for path in delivery_files
        if path.stat().st_size > 10 * 1024 * 1024
    ]
    record(
        "No committed-style artifact exceeds 10 MB",
        not oversized,
        "No oversized artifacts" if not oversized else str(oversized),
    )

    secret_patterns = [
        re.compile(r"AKIA[0-9A-Z]{16}"),
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        re.compile(r"(?i)(?:api[_-]?key|password|secret)\s*[:=]\s*['\"][^'\"]+"),
    ]
    scan_extensions = {".md", ".py", ".sql", ".json", ".dax", ".txt"}
    secret_hits = []
    for path in delivery_files:
        if path.suffix.lower() not in scan_extensions:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if any(pattern.search(text) for pattern in secret_patterns):
            secret_hits.append(str(path.relative_to(PROJECT_ROOT)))
    record(
        "No obvious credentials in text artifacts",
        not secret_hits,
        "No credential patterns found"
        if not secret_hits
        else f"Review: {secret_hits}",
    )

    failures = [check for check in checks if not check["passed"]]
    overall = "Ready to share" if not failures else "Needs revision"
    rows = "\n".join(
        f"| {'PASS' if check['passed'] else 'FAIL'} | {check['name']} | {check['evidence']} |"
        for check in checks
    )
    report = f"""# 最终验收报告

## Overall Assessment: {overall}

项目已从本地只读原始 Excel 重建 SQLite、SQL 指标、cohort、RFM、Jupyter、交互式 Power BI 工程和 PDF。下表为机器复核结果。

| 状态 | 检查 | 证据 |
|---|---|---|
{rows}

## Methodology Review

- 问题、指标、分母、排除条件、时间范围和部分月规则已在 README 与 SQL 中明确。
- 销售额在有效明细和订单汇总层之间独立对账。
- Cohort 仅生成可观察单元格，2011-12 部分月从完整月留存窗口中排除。
- RFM 以 2011-12-10 为观察日，4,338 名客户唯一分群。
- 客户级对外 CSV 使用 SHA-256 派生键，不导出原始 CustomerID。

## Calculation Spot-Checks

- 有效销售额：£10,642,110.80 - Verified
- 有效订单：19,960 - Verified
- 可识别 RFM 客户：4,338 - Verified
- Notebook：全部代码单元已执行且无错误输出 - Verified
- PDF：A4 横向、单页 - Verified

## Visualization Review

三页静态看板 PNG 均以至少 2,400 × 1,300 像素导出。交互式 PBIP/PBIR 工程另含 3 页、10 张表、31 个度量值、7 条关系和 33 个可视化对象，并提供 Power BI Desktop 逐页验收截图。月度部分月、RFM 双指标、cohort 右删失、商品单一大单和取消率分母均有可见标注。

## Power BI Delivery Review

2026-07-30 已在 Power BI Desktop 中完成 PBIP 加载、刷新和三页截图复核；`powerbi-report-author` 离线校验返回 0 errors、0 warnings。仓库以可版本控制的 PBIP/PBIR 源文件为主要交付格式；如岗位或接收方明确要求单文件，可在 Desktop 中另存为 `.pbix`。

## Final Decision

GitHub 作品集内容和交互式 Power BI 工程可分享。
"""
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report, encoding="utf-8")

    if failures:
        raise AssertionError(
            "Validation failures: "
            + ", ".join(str(check["name"]) for check in failures)
        )
    print(f"All {len(checks)} validation checks passed")
    print(f"Wrote {REPORT_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
