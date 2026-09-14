# 交互式 Power BI 交付

## 打开方式

在 Power BI Desktop 中打开 [`OnlineRetailAnalysis.pbip`](OnlineRetailAnalysis.pbip)。该工程包含完整报表和语义模型，不需要按图片手工重建页面。

首次打开或本地 CSV 更新后，点击一次“刷新”。数据源使用仓库内 `dashboard/data/*.csv`；当前工程位于 `D:/Internship/online-retail-analysis`，可直接使用现有路径。

## 报表内容

- `经营总览`：收入、订单、客单价、客户数、取消率、月度趋势与重点市场。
- `客户价值与留存`：复购、RFM、Cohort 留存与高价值风险客户。
- `市场、商品与取消`：国家结构、跨境收入、商品表现、取消率与市场明细。
- 页面包含日期、国家、客户分群等筛选，以及图表之间的联动交互。

语义模型包含 10 张表、31 个度量值和 7 条关系；报表包含 3 页、33 个可视化对象。

## 版本控制与单文件导出

仓库交付的是 Power BI Project（PBIP/PBIR）源文件。这种格式可直接在 Power BI Desktop 中打开，同时便于 Git 查看和追踪报表、模型的变化。

如果需要单文件 `.pbix`，打开项目后在 Power BI Desktop 中使用“文件 → 另存为”即可生成；`.pbix` 不是本仓库的主要版本控制格式。

## 复现与验证

在仓库根目录执行：

```powershell
node scripts/build_powerbi_report.mjs all
powerbi-report-author validate powerbi/OnlineRetailAnalysis.pbip --pretty
```

报表生成脚本会重建三页 PBIR 定义；验证命令应返回 `0 errors, 0 warnings`。

复核截图位于 [`screenshots`](screenshots)，设计约束记录于 [`../_brief/report-spec.md`](../_brief/report-spec.md)。
