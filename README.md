# 跨境电商用户价值与复购分析

基于 UCI Online Retail 交易明细，使用 SQLite、SQL 与 Python 回答一个统一业务问题：

> 如何识别高价值客户、复购薄弱环节和重点市场，为客户运营与商品策略提供建议？

## 项目状态

| 阶段 | 内容 | 状态 |
|---|---|---|
| 第 1 天 | 数据理解、字段字典、质量概览、指标口径 | 已完成 |
| 第 2 天 | SQLite 数据库、清洗视图、订单宽表 | 已完成 |
| 第 3 天 | 核心 KPI、贡献分析、月度异常拆解 | 已完成 |
| 第 4 天 | Cohort 留存与复购 | 已完成 |
| 第 5 天 | RFM 客户分群 | 已完成 |
| 第 6 天 | 三页业务看板与结论 | 已完成 |
| 第 7 天 | Notebook、完整文档、一页 PDF 与最终验收 | 待完成 |

## 业务问题

1. 月度销售额、订单量、客单价和活跃客户如何变化？
2. 哪些国家、商品和客户贡献主要销售额？
3. 新客户在首购后第 1、2、3 个月的留存表现如何？
4. 客户复购率如何，不同 RFM 客群有何差异？
5. 取消订单集中在哪些月份、市场、商品或客户？
6. 哪三项业务动作最值得优先执行？

## 指标口径

| 指标 | 项目口径 |
|---|---|
| 有效销售额 | 有效明细行 `Quantity × UnitPrice` 的合计，币种为英镑 |
| 有效订单 | 订单号不以 `C` 开头、数量大于 0、单价大于 0，且明细去除完全重复行 |
| 订单量 | 有效订单的 `InvoiceNo` 去重计数 |
| 客单价 | 有效销售额 ÷ 有效订单量 |
| 活跃客户 | 当期有效订单中非空 `CustomerID` 的去重计数 |
| 复购客户 | 数据观察期内有至少 2 个有效订单的已识别客户 |
| 复购率 | 复购客户数 ÷ 有有效订单的已识别客户数 |
| 取消率 | 订单号以 `C` 开头的订单数 ÷ 全部可识别 `InvoiceNo` 数 |
| 月度留存率 | 某首购月份客户在第 N 个自然月仍有购买的人数 ÷ 该批首购客户数 |
| RFM | 以数据最大交易日后 1 天为观察日；最近购买间隔、有效订单频次、累计有效销售额 |

## 数据处理原则

- 原始 Excel 只读保存，不直接修改，也不提交 Git。
- 完全重复明细保留在原始表，在清洗视图中仅保留一条，并记录前后数量。
- 取消订单用于取消分析，但不计入有效销售额、订单、留存、复购或 RFM。
- 非取消但数量小于等于 0、单价小于等于 0 的明细不计入有效销售。
- 缺失 `CustomerID` 的有效交易计入销售额和订单量，但不进入客户、留存、复购和 RFM 分析。
- 缺失商品描述不影响以 `StockCode` 为键的计算，展示时回退为“未知描述”。
- 极端正值不自动截尾或删除；先通过 IQR/分位数检查，在有明确业务证据时才调整，避免误删真实大单。
- 时间按数据源中的英国本地交易时间解释；按自然月汇总。
- 数据没有成本、利润、流量、广告或汇率字段，因此不计算利润率、转化率、ROI 或跨币种指标。

## 数据来源

- UCI Machine Learning Repository: [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail)
- DOI: [10.24432/C5BW33](https://doi.org/10.24432/C5BW33)
- 许可：CC BY 4.0
- 官方说明：英国非实体零售商 2010-12-01 至 2011-12-09 的交易；`InvoiceNo` 以 `C` 开头代表取消。

字段字典、下载方式与原始数据管理见 [`data/README.md`](data/README.md)。

## 第 1 天数据质量概览

| 检查项 | 实测结果 |
|---|---:|
| 原始明细行 | 541,909 |
| 日期范围 | 2010-12-01 08:26 至 2011-12-09 12:50 |
| 去重订单号 | 25,900 |
| 可识别客户 | 4,372 |
| 国家/市场 | 38 |
| 完全重复行（保留首条时删除） | 5,268 |
| 取消订单 | 3,836 |
| 缺失客户 ID 的明细行 | 135,080 |
| 缺失商品描述的明细行 | 1,454 |
| 非正数量明细行 | 10,624 |
| 非正单价明细行 | 2,517 |

UCI 页面展示“Has Missing Values? No”，但下载文件的实测结果显示 `CustomerID` 和 `Description` 存在缺失。本项目以原始文件实测结果为准，并在客户分析中明确排除不可识别客户。

完整机器可读结果：

- [`results/day1_dataset_profile.json`](results/day1_dataset_profile.json)
- [`results/day1_column_profile.csv`](results/day1_column_profile.csv)
- [`results/day1_issue_summary.csv`](results/day1_issue_summary.csv)

## 第 2 天清洗结果

| 清洗步骤 | 保留行数 | 本步移除 |
|---|---:|---:|
| 原始明细 | 541,909 | 0 |
| 完全重复明细去重 | 536,641 | 5,268 |
| 排除取消订单明细 | 527,390 | 9,251 |
| 排除非正数量 | 526,054 | 1,336 |
| 排除非正单价 | 524,878 | 1,176 |

有效明细汇总为 19,960 个有效订单，销售额为 £10,642,110.80；另有 3,836 个取消订单。订单和明细销售额已对账。订单内客户与国家均无冲突；42 个订单包含多个明细时间戳，订单时间统一取最早明细时间。

实现与证据：

- [`sql/01_schema.sql`](sql/01_schema.sql)：原始表及索引
- [`sql/02_cleaning.sql`](sql/02_cleaning.sql)：清洗视图、订单表、取消表及审计表
- [`results/day2_cleaning_audit.csv`](results/day2_cleaning_audit.csv)
- [`results/day2_database_summary.json`](results/day2_database_summary.json)

## 第 3 天 KPI 摘要

- 有效销售额 £10,642,110.80，19,960 个有效订单，客单价 £533.17。
- 4,338 个可识别客户贡献 £8,887,208.89；无法归属客户的销售额占 16.49%。
- 取消订单号率为 14.81%，仅代表带 `C` 标记的订单号比例，不等同于退款完成率。
- 英国贡献 84.59% 的销售额，月度净变化高度受英国市场驱动。
- 2011-11 是最高完整月（£1,503,866.78），较 10 月增长 30.63%；英国增加 £384,529.93，其他市场的负向变化抵消了一部分增量。
- 2011-12 只有前 9 天，不与完整月份直接比较。
- 商品 `23843` 的 £168,469.60 来自单一客户的单一大单，保留在总额中但不视为稳定畅销证据。

实现与完整发现：

- [`sql/03_kpi.sql`](sql/03_kpi.sql)
- [`results/day3_findings.md`](results/day3_findings.md)
- [`results/day3_kpi_summary.json`](results/day3_kpi_summary.json)

## 第 4 天留存与复购摘要

- 可识别客户观察期复购率为 65.58%（2,845 / 4,338）。
- 复购客户贡献可识别客户销售额的 93.09%。
- 在同一组具有完整三个月观察窗的 3,317 名客户上，首购后第 1、2、3 月留存分别为 23.64%、24.45%、26.92%。
- 这里的留存是“当月是否购买”，不是连续存活率，因此后月可以高于前月。
- 客户量至少 30 的市场中，德国、法国、英国复购率分别为 72.34%、67.82%、65.56%。
- Cohort 计算排除只覆盖前 9 天的 2011-12；市场按首次有效订单归属。

实现与完整发现：

- [`sql/04_cohort_retention.sql`](sql/04_cohort_retention.sql)
- [`results/day4_findings.md`](results/day4_findings.md)
- [`results/day4_retention_summary.json`](results/day4_retention_summary.json)

## 第 5 天 RFM 摘要

- RFM 观察日为 2011-12-10，所有 4,338 个可识别客户均唯一分群。
- 896 名 Champions 占客户 20.65%，贡献可识别客户收入的 63.40%。
- 532 名 High Value At Risk 贡献 £963,814.86，平均 142.73 天未购买。
- 474 名 Potential 平均 16.59 天未购买，已有 2.42 个有效订单，是首购后培育对象。
- 1,226 名 Hibernating 占客户 28.26%，但只贡献 4.53% 收入，适合低成本自动化触达。
- Champions 的客户订单取消率为 17.37%，保护核心客户时应同时排查取消体验。

实现、分群规则与完整发现：

- [`sql/05_rfm.sql`](sql/05_rfm.sql)
- [`results/day5_findings.md`](results/day5_findings.md)
- [`results/day5_rfm_summary.json`](results/day5_rfm_summary.json)

## 第 6 天看板与建议

三页静态预览已经过视觉检查：

- [经营总览](dashboard/overview.png)
- [客户价值与留存](dashboard/customer.png)
- [市场、商品与取消](dashboard/market_product.png)

Power BI Desktop x64 `2.156.951.0` 已安装。仓库提供 8 张可直接导入的数据表、DAX 度量值、主题、逐页字段映射和验收步骤；由于当前桌面控制连接不可用，不提交未经 Power BI 实际打开验证的伪造 `.pbix`。

三项优先业务动作：

1. 优先召回 532 名 High Value At Risk，而不是对 1,226 名低价值沉睡客户投入高成本人工运营。
2. 围绕首购后第 1-3 月约 24%-27% 的留存窗口，对 Potential 和 New Customers 建立生命周期触达。
3. 保护 Champions 的订单体验，并用订单数、客户数约束商品畅销判断，隔离 `23843` 的单一大单异常。

实现与完整说明：

- [`dashboard/README.md`](dashboard/README.md)
- [`dashboard/power_bi_build_guide.md`](dashboard/power_bi_build_guide.md)
- [`results/day6_dashboard_findings.md`](results/day6_dashboard_findings.md)

## 快速开始

```powershell
python scripts/01_data_understanding.py
python scripts/02_build_database.py
python scripts/03_run_kpis.py
python scripts/04_run_retention.py
python scripts/05_run_rfm.py
python scripts/06_build_dashboard.py
```

脚本默认读取 `data/raw/Online Retail.xlsx`，并在 `results/` 生成可审计的数据质量结果。

## 目录

```text
online-retail-analysis/
  README.md
  data/
    README.md
    raw/                       # 本地只读原始文件，不提交
    processed/                 # 可重建数据库和中间数据，不提交
  sql/
  scripts/
  notebooks/
  dashboard/
  report/
  results/
  tests/
```
