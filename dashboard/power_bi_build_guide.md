# Power BI Desktop 搭建指南

本机已安装 Microsoft Power BI Desktop x64 `2.156.951.0`。由于当前自动桌面控制连接不可用，仓库不虚构一个未经 Power BI 打开验证的 `.pbix`；这里提供完整数据模型、DAX、主题、字段映射和三页成品预览，按以下步骤可在 Power BI Desktop 中复建并保存为 `online_retail_analysis.pbix`。

## 1. 导入数据

在 Power BI Desktop 选择“获取数据 → 文本/CSV”，从 `dashboard/data/` 导入：

| Power BI 表名 | 文件 | 粒度 |
|---|---|---|
| `FactOrders` | `FactOrders.csv` | 一行一个有效订单 |
| `DimCustomers` | `DimCustomers.csv` | 一行一个匿名客户 |
| `MonthlyKPI` | `MonthlyKPI.csv` | 一行一个自然月 |
| `CountrySummary` | `CountrySummary.csv` | 一行一个国家/市场 |
| `ProductSummary` | `ProductSummary.csv` | 一行一个商品代码 |
| `CohortRetention` | `CohortRetention.csv` | cohort × 月序 |
| `RFMSegments` | `RFMSegments.csv` | 一行一个 RFM 客群 |
| `CancellationCountry` | `CancellationCountry.csv` | 一行一个国家/市场 |

`dataset_manifest.json` 记录每个表的行数与字段。客户键已哈希，原始 `CustomerID` 未导出。

## 2. 数据类型与关系

1. `FactOrders[invoice_date]` 设为日期/时间，`revenue_gbp` 设为定点小数。
2. `DimCustomers[snapshot_date]`、`first_order_at`、`last_order_at` 设为日期或日期/时间。
3. 建立多对一关系：`FactOrders[customer_key]` → `DimCustomers[customer_key]`，筛选方向为单向。
4. `ANONYMOUS` 不存在于客户维表，因此匿名订单保留在事实表，但不会进入客户分群。
5. 其余汇总表作为看板专用事实表使用，避免错误的多对多关系。

## 3. 主题与度量值

1. “视图 → 主题 → 浏览主题”，导入 `dashboard/theme.json`。
2. 按 `dashboard/measures.dax` 新建度量值。
3. 金额统一显示为英镑；比率保留 1-2 位小数。

## 4. 三页字段映射

### 第 1 页：经营总览

- 卡片：`[Total Revenue]`、`[Order Count]`、`[Average Order Value]`、`[Identified Customers]`、`[Cancellation Rate]`。
- 折线图：X=`MonthlyKPI[invoice_month]`，Y=`SUM(MonthlyKPI[revenue_gbp])`。
- 柱形图：X=`MonthlyKPI[invoice_month]`，Y=`SUM(MonthlyKPI[order_count])`。
- 在 2011-12 标注“部分月：截至 12 月 9 日”，不要把它和完整月直接环比。

### 第 2 页：客户价值与留存

- 卡片：复购率、复购客户收入占比、Champions 收入占比、高价值风险客户数。
- 矩阵：行=`CohortRetention[cohort_month]`，列=`month_number`，值=`[Cohort Retention]`，使用蓝色条件格式。
- 簇状条形图：Y=`RFMSegments[rfm_segment]`，值=`customer_share` 与 `revenue_share`。
- 切片器：`DimCustomers[rfm_segment]`、`DimCustomers[primary_country]`。

### 第 3 页：市场、商品与取消

- 条形图：`CountrySummary[country]` × `revenue_gbp`，页面筛选 `market_scope = cross_border`。
- 条形图：`ProductSummary[description]` × `revenue_gbp`，筛选 `product_type = merchandise`，工具提示加入 `stock_code`、`order_count`、`active_customers`。
- 散点图：X=`CancellationCountry[all_identifiable_orders]`，Y=`cancellation_rate`，大小可使用关联后的市场销售额；设置最小订单数 30。
- 对商品 `23843` 添加说明：£168.5k 仅来自 1 个订单，不能视为稳定畅销。

## 5. 视觉与验收

- 页面画布使用 16:9；背景 `#F6F8FB`，卡片白色。
- 每页只回答 1-2 个业务问题，标题保持中性描述，结论放在页底说明框。
- 检查卡片和图表总额能与 `results/day3_kpi_summary.json`、`day4_retention_summary.json`、`day5_rfm_summary.json` 对账。
- 保存 `.pbix` 后导出三页 PNG，与仓库中的 `overview.png`、`customer.png`、`market_product.png` 进行视觉核对。

微软当前文档说明 PBIP/PBIR 项目只能由 Power BI Desktop 创建或转换；因此本项目不手工伪造未经 Desktop 验证的项目文件。

