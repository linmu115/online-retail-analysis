# 三页业务看板

## 第 1 页：经营总览

![经营总览](overview.png)

回答销售额、订单、客单价、客户与取消的总体表现，并明确标记 2011-12 为只覆盖前 9 天的部分月。

## 第 2 页：客户价值与留存

![客户价值与留存](customer.png)

回答首购后留存薄弱环节，以及不同 RFM 客群的规模与收入贡献差异。

## 第 3 页：市场、商品与取消

![市场、商品与取消](market_product.png)

回答主要跨境市场和商品贡献，并用订单分母与取消率共同识别风险。

## Power BI 交付

- [`../powerbi/OnlineRetailAnalysis.pbip`](../powerbi/OnlineRetailAnalysis.pbip)：已在 Power BI Desktop 中加载、刷新并逐页复核的三页交互式报告。
- [`../powerbi/README.md`](../powerbi/README.md)：打开方式、模型规模、复现与单文件导出说明。
- `data/`：8 张可直接导入的事实/维度/汇总表，客户 ID 已匿名化。
- `measures.dax`：核心度量值。
- `theme.json`：看板主题。
- `power_bi_build_guide.md`：保留的手工复建与字段映射参考。
- `chart_map.md`：图表问题、字段、支撑结论和配色策略。

仓库以可版本控制的 PBIP/PBIR 源文件为主要交付格式；如需单文件，可在 Power BI Desktop 中另存为 `.pbix`。
