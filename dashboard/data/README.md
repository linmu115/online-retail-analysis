# Power BI 数据集

本目录由 `scripts/06_build_dashboard.py` 生成，用于 Power BI Desktop 导入。

- 客户标识已转换为 SHA-256 派生的作品集键。
- 原始 `CustomerID` 不会写入本目录。
- 订单事实表仅 19,960 行；产品和 cohort 使用聚合表，避免把 52 万余条清洗明细重复提交到 Git。
- 运行第 2-6 天脚本即可刷新全部文件。
- `dataset_manifest.json` 记录表名、文件、行数和字段。

