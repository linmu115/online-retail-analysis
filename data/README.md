# 数据说明与字段字典

## 来源与下载

数据来自 UCI Machine Learning Repository 的 [Online Retail 数据集](https://archive.ics.uci.edu/dataset/352/online+retail)，许可为 CC BY 4.0。

下载压缩包：

```powershell
Invoke-WebRequest `
  -Uri "https://archive.ics.uci.edu/static/public/352/online+retail.zip" `
  -OutFile "data/raw/online-retail.zip"
Expand-Archive -LiteralPath "data/raw/online-retail.zip" -DestinationPath "data/raw" -Force
```

期望文件：`data/raw/Online Retail.xlsx`。原始文件只读保存，不进入 Git；文件哈希、行数和日期范围由 `scripts/01_data_understanding.py` 写入 `results/day1_dataset_profile.json`。

## 字段字典

| 字段 | 类型 | 业务含义 | 本项目处理 |
|---|---|---|---|
| `InvoiceNo` | 文本 | 订单号；以 `C` 开头表示取消 | 标准化为文本；订单级去重键 |
| `StockCode` | 文本 | 商品代码 | 商品分析主键；不假设一定是纯数字 |
| `Description` | 文本 | 商品描述 | 缺失时展示为“未知描述”，计算仍使用 `StockCode` |
| `Quantity` | 整数 | 该订单明细的商品数量 | 非正数量不计入有效销售 |
| `InvoiceDate` | 日期时间 | 交易生成的本地日期和时间 | 按英国本地自然月汇总 |
| `UnitPrice` | 小数 | 单位价格 | 英镑；非正单价不计入有效销售 |
| `CustomerID` | 文本 | 客户编号 | 空值可进入销售 KPI，但不进入客户分析 |
| `Country` | 文本 | 客户所在国家/市场 | 去除首尾空格；用于市场拆解 |

## 分析粒度

- 原始粒度：订单商品明细行。
- 订单粒度：`InvoiceNo` 汇总后的一行订单。
- 客户粒度：非空 `CustomerID` 汇总后的一行客户。
- Cohort 粒度：客户首购自然月 × 距首购月的月序。

## 已知限制

- 数据代表一家英国零售商，不等同于整个跨境电商市场。
- 数据只有约一年，季节性和长期生命周期判断有限。
- 缺少商品成本、营销触点、渠道、访问和履约字段。
- 取消订单不能完全等同于实际退款；数据中没有退款完成状态。
- 未识别客户不能进入留存与 RFM，客户结论仅代表可识别客户。

