# 跨境电商用户价值与复购分析

使用 SQLite、SQL、Python、Jupyter 与 Power BI 交付材料分析 UCI Online Retail 的 541,909 条交易明细，回答一个统一业务问题：

> 如何识别高价值客户、复购薄弱环节和重点市场，为客户运营与商品策略提供建议？

[一页结论 PDF](report/executive_summary.pdf) · [可复现 Jupyter notebook](notebooks/data_quality_and_analysis.ipynb) · [Power BI 搭建指南](dashboard/power_bi_build_guide.md)

## 结论先行

- 有效销售额 £10.64m、19,960 个有效订单、客单价 £533.17；2011-11 是最高完整月。
- 观察期复购率为 65.58%，复购客户贡献可识别客户收入的 93.09%。
- 同一批具备完整三个月观察窗的客户，M1/M2/M3 留存为 23.64% / 24.45% / 26.92%。
- Champions 只占客户 20.65%，却贡献可识别客户收入的 63.40%。
- 532 名 High Value At Risk 历史收入 £963.8k、平均 142.73 天未购买，是优先召回对象。
- 英国贡献 84.59% 总销售额；商品 `23843` 的 £168.5k 只来自单一订单，不能视为稳定畅销信号。

## 三页看板

### 经营总览

![经营总览](dashboard/overview.png)

### 客户价值与留存

![客户价值与留存](dashboard/customer.png)

### 市场、商品与取消

![市场、商品与取消](dashboard/market_product.png)

三页图片已逐页检查，无标签重叠或裁切。Power BI Desktop x64 `2.156.951.0` 已安装；仓库包含 8 张可导入表、DAX、主题和逐页字段映射。当前桌面控制连接不可用，因此没有伪造未经 Power BI Desktop 实际打开验证的 `.pbix`。

## 业务问题

1. 月度销售额、订单量、客单价和活跃客户如何变化？
2. 哪些国家、商品和客户贡献主要销售额？
3. 新客户在首购后第 1、2、3 个月的留存表现如何？
4. 客户复购率如何，不同 RFM 客群有何差异？
5. 取消订单集中在哪些月份、市场、商品或客户？
6. 哪三项业务动作最值得优先执行？

## 数据与指标口径

数据来自 UCI Machine Learning Repository 的 [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail)，许可为 CC BY 4.0，时间范围为 2010-12-01 至 2011-12-09。字段说明和下载方式见 [`data/README.md`](data/README.md)。

| 指标 | 项目口径 |
|---|---|
| 有效销售额 | 有效明细行 `Quantity × UnitPrice` 的合计，币种为英镑 |
| 有效订单 | 订单号不以 `C` 开头、数量大于 0、单价大于 0，且完全重复明细仅保留一条 |
| 订单量 | 有效 `InvoiceNo` 去重计数 |
| 客单价 | 有效销售额 ÷ 有效订单量 |
| 活跃客户 | 当期有效订单中非空 `CustomerID` 的去重计数 |
| 复购客户 | 观察期内至少有 2 个有效订单的可识别客户 |
| 复购率 | 复购客户数 ÷ 有有效订单的可识别客户数 |
| 取消订单号率 | 订单号以 `C` 开头的订单数 ÷ 全部可识别 `InvoiceNo` 数 |
| 月度留存率 | 某首购月客户在第 N 个自然月仍有购买的人数 ÷ 该 cohort 客户数 |
| RFM | 以 2011-12-10 为观察日的最近购买间隔、有效订单频次、累计销售额 |

关键处理原则：

- 原始 Excel 只读保存并排除出 Git，所有结果由代码重建。
- 匿名订单进入销售 KPI，但不进入客户、留存、复购或 RFM。
- 取消订单用于取消分析，不进入有效销售。
- 极端正值不自动删除或截尾；保留总额，同时结合订单数和客户数解释。
- 2011-12 只覆盖前 9 天，在趋势和 cohort 中按部分月处理。
- 数据没有成本、利润、流量、广告和履约状态，不计算利润率、转化率或 ROI。

## 方法与可复现链路

```mermaid
flowchart LR
    A["UCI 原始 Excel<br/>541,909 行"] --> B["SQLite 原始表"]
    B --> C["SQL 清洗视图<br/>去重/取消/非正值"]
    C --> D["订单宽表<br/>19,960 单"]
    D --> E["核心 KPI 与贡献"]
    D --> F["Cohort 与复购"]
    D --> G["RFM 分群"]
    E --> H["Jupyter / 结果表"]
    F --> H
    G --> H
    H --> I["三页看板 / Power BI 数据"]
    H --> J["一页结论 PDF"]
```

SQL 文件：

- [`sql/01_schema.sql`](sql/01_schema.sql)：原始表与索引
- [`sql/02_cleaning.sql`](sql/02_cleaning.sql)：清洗视图、订单表、取消表和清洗审计
- [`sql/03_kpi.sql`](sql/03_kpi.sql)：月度 KPI、贡献表、取消切片和月度市场拆解
- [`sql/04_cohort_retention.sql`](sql/04_cohort_retention.sql)：首购月、cohort、复购与分市场复购
- [`sql/05_rfm.sql`](sql/05_rfm.sql)：RFM 评分、互斥分群和客群对比

## 数据质量与清洗

UCI 页面展示“Has Missing Values? No”，但下载文件实测存在 `CustomerID` 和 `Description` 缺失。本项目以原始文件实测结果为准。

| 检查项 | 实测结果 |
|---|---:|
| 原始明细行 | 541,909 |
| 日期范围 | 2010-12-01 08:26 至 2011-12-09 12:50 |
| 去重订单号 | 25,900 |
| 缺失客户 ID 的明细行 | 135,080 |
| 缺失商品描述的明细行 | 1,454 |
| 完全重复行（保留首条时删除） | 5,268 |
| 取消订单 | 3,836 |
| 非正数量明细行 | 10,624 |
| 非正单价明细行 | 2,517 |

| 清洗步骤 | 保留行数 | 本步移除 |
|---|---:|---:|
| 原始明细 | 541,909 | 0 |
| 完全重复明细去重 | 536,641 | 5,268 |
| 排除取消订单明细 | 527,390 | 9,251 |
| 排除非正数量 | 526,054 | 1,336 |
| 排除非正单价 | 524,878 | 1,176 |

订单和明细销售额已对账。订单内客户与国家均无冲突；42 个订单包含多个明细时间戳，订单时间统一取最早明细时间。

## 关键发现

### 收入与月度变化

- 有效销售额 £10,642,110.80，19,960 单，客单价 £533.17。
- 2011-11 是最高完整月，销售额 £1,503,866.78，较 10 月增长 30.63%。
- 英国市场增加 £384,529.93，解释 11 月净增长的 109.05%；荷兰和澳大利亚回落抵消部分增量。
- 2011-12 表面环比下降 57.59%，但只覆盖前 9 天，不能解释为完整月业务下滑。

### 留存与复购

- 4,338 个可识别客户中，2,845 个至少有 2 个有效订单，复购率 65.58%。
- 复购客户贡献 £8,273,219.33，占可识别客户收入 93.09%。
- 同一批 3,317 名客户的 M1/M2/M3 留存为 23.64% / 24.45% / 26.92%。
- 客户量至少 30 的市场中，德国、法国、英国复购率分别为 72.34%、67.82%、65.56%。

### RFM 与取消

- 896 名 Champions 贡献 £5.63m，占可识别客户收入 63.40%。
- 532 名 High Value At Risk 贡献 £963.8k，平均 142.73 天未购买。
- 1,226 名 Hibernating 占客户 28.26%，但仅贡献 4.53% 收入。
- Champions 的客户订单取消率为 17.37%；取消分析需要同时看比例、订单分母与客户价值。

完整证据见 [`results/`](results/) 中按 Day 1-6 保存的 CSV、JSON 与 findings 文件。

## 三项优先建议

1. **精准召回高价值沉默客户。** 优先触达 532 名 High Value At Risk，再考虑全量沉睡客户；按历史商品、客单价和市场制定差异化触达。
2. **经营首购后 1-3 个月。** 对 474 名 Potential 和 230 名 New Customers 设置感谢、关联商品、补货与召回触达，用同 cohort 留存和复购订单数评估。
3. **保护核心客户并约束商品判断。** 排查 Champions 的取消原因；优先关注多订单、多客户商品，把 `23843` 一类单一大单单独标记。

这些建议是基于观察数据的优先级判断，不是已验证的因果提升。

## 运行方式

环境：Python 3.11+、SQLite 3。安装依赖后，从项目根目录依次执行：

```powershell
python -m pip install -r requirements.txt
python scripts/01_data_understanding.py
python scripts/02_build_database.py
python scripts/03_run_kpis.py
python scripts/04_run_retention.py
python scripts/05_run_rfm.py
python scripts/06_build_dashboard.py
python scripts/07_build_notebook.py
python scripts/07_build_report.py
python scripts/07_validate_project.py
```

原始文件下载命令见 [`data/README.md`](data/README.md)。Notebook 已通过 Jupyter 内核从头执行；数据库和原始大文件不会提交 Git。

## 交付物

- [可复现 Jupyter notebook](notebooks/data_quality_and_analysis.ipynb)
- [三页看板及 Power BI 材料](dashboard/README.md)
- [一页结论 PDF](report/executive_summary.pdf)
- [简历项目条目](report/resume_project_entry.md)
- [最终验收报告](report/validation_report.md)

## 项目限制

- 单一英国零售商、约一年数据，外推到整个跨境电商市场需谨慎。
- 取消订单号不等于退款完成，缺少退款状态和履约原因。
- 16.49% 有效销售额无法归属客户，客户结论只代表可识别客户。
- 缺少成本、利润、流量、广告、渠道和汇率字段。
- RFM 是历史行为分群，不是未来价值预测模型。
- Power BI `.pbix` 需要在 Desktop 中按搭建指南完成界面复建和保存。

## 七天实施状态

| 天 | 交付 | 状态 |
|---|---|---|
| Day 1 | 数据理解、字段字典、质量概览、指标口径 | 完成 |
| Day 2 | SQLite 原始层、清洗层、订单层、清洗审计 | 完成 |
| Day 3 | KPI、贡献分析、月度异常拆解 | 完成 |
| Day 4 | Cohort 留存与整体/分市场复购 | 完成 |
| Day 5 | RFM 分群与客群比较 | 完成 |
| Day 6 | 三页看板、Power BI 数据与业务建议 | 完成 |
| Day 7 | Jupyter、README、PDF、简历条目与全链路验收 | 完成 |

每一天对应一个独立 Git 提交。


## 许可协议

本项目的原创内容采用 [MITNC-1.0（MIT + NO CLAUDE）](LICENSE)。第三方代码、数据及其他素材沿用各自的许可条款。
