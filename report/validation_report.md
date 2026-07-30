# 最终验收报告

## Overall Assessment: Ready to share

项目已从本地只读原始 Excel 重建 SQLite、SQL 指标、cohort、RFM、Jupyter、交互式 Power BI 工程和 PDF。下表为机器复核结果。

| 状态 | 检查 | 证据 |
|---|---|---|
| PASS | Required artifacts exist | All required files present |
| PASS | Raw and cleaning counts reconcile | raw=541,909; lines=524,878; orders=19,960 |
| PASS | Line and order revenue reconcile | lines=£10,642,110.80; orders=£10,642,110.80 |
| PASS | Cohort calculations are bounded | invalid cohort cells=0 |
| PASS | RFM customer and segment grain reconcile | customers=4,338; segment total=4,338 |
| PASS | Jupyter notebook executed top-to-bottom | code cells=8; unexecuted=[]; errors=0 |
| PASS | Dashboard images have portfolio resolution | overview.png=2841x1536; customer.png=2837x1536; market_product.png=2911x1536 |
| PASS | Power BI project structure reconciles | pages=3; tables=10; measures=31; relationships=7; visuals=33; screenshots=3 |
| PASS | Executive summary PDF is exactly one page | pages=1; bytes=216,048 |
| PASS | Public customer exports exclude raw CustomerID | All customer exports use customer_key |
| PASS | Raw workbook is excluded from Git | data/raw/Online Retail.xlsx |
| PASS | No committed-style artifact exceeds 10 MB | No oversized artifacts |
| PASS | No obvious credentials in text artifacts | No credential patterns found |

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
