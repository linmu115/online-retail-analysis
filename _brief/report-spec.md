# Online Retail 交互式 Power BI 报表规格

## 目标与受众

- 目标受众：数据分析岗位面试官、业务负责人和经营分析同事。
- 核心任务：用三页报告说明经营趋势、客户价值与留存、市场/商品/取消风险，并允许读者通过月份、RFM 客群和国家筛选器自行验证结论。
- 已批准的设计基线：`dashboard/overview.png`、`dashboard/customer.png`、`dashboard/market_product.png`。
- 语言与单位：页面文字使用简体中文；金额统一为英镑；比率保留 1–2 位小数。

## 数据与语义模型

### 数据源

从 `dashboard/data/` 导入以下 CSV：

- `FactOrders`：19,960 个有效订单。
- `DimCustomers`：4,338 个匿名化可识别客户。
- `MonthlyKPI`：13 个自然月，2011-12 仅覆盖前 9 天。
- `CountrySummary`、`ProductSummary`、`CohortRetention`、`RFMSegments`、`CancellationCountry`：看板专用汇总表。

### 新增维表

- `DimMonth`：从 `MonthlyKPI[invoice_month]` 派生月份起始日、月份标签和完整月标记，同时关联 `FactOrders` 与 `MonthlyKPI`。
- `DimCountry`：合并事实表与国家汇总表中的国家列表，同时关联 `FactOrders`、`CountrySummary` 与 `CancellationCountry`。
- `RFMSegments` 作为客群维表，通过 `rfm_segment` 单向筛选 `DimCustomers`。

### 关系

- `DimCustomers[customer_key]` 1 → * `FactOrders[customer_key]`，单向。
- `DimMonth[month_start]` 1 → * `FactOrders[invoice_month]`，单向。
- `DimMonth[month_start]` 1 → 1 `MonthlyKPI[invoice_month]`，单向。
- `DimCountry[country]` 1 → * `FactOrders[country]`，单向。
- `DimCountry[country]` 1 → 1 `CountrySummary[country]`，单向。
- `DimCountry[country]` 1 → 1 `CancellationCountry[country]`，单向。
- `RFMSegments[rfm_segment]` 1 → * `DimCustomers[rfm_segment]`，单向。
- `ProductSummary` 与 `CohortRetention` 保持独立汇总事实表，避免错误的多对多传播。

### 核心度量值

- 订单：`Total Revenue`、`Order Count`、`Average Order Value`、`Identified Customers`。
- 月度：`Monthly Revenue`、`Monthly Orders`、`Monthly Revenue MoM %`、`Complete Month Revenue`、`Partial Month Revenue`。
- 客户：`Repeat Customers`、`Repeat Purchase Rate`、`Repeat Customer Revenue Share`、`Champions Revenue Share`、`High Value At Risk Customers`。
- 留存与取消：`Cohort Retention`、`Cancellation Rate`、`Cancelled Orders`、`Identifiable Orders`。
- 市场与商品：`UK Revenue Share`、`Cross-Border Revenue`、`Country Revenue`、`Product Revenue`、`Broad Demand Product`。

### 数据约束

- `ANONYMOUS` 订单保留在订单事实表，但不进入客户画像和 RFM。
- 2011-12 是部分月，不能与完整月直接环比；趋势图用橙色部分月点标记。
- 取消数据只有全观察期国家级汇总，不接受月份筛选。
- 商品汇总没有国家粒度，不接受国家筛选。
- 商品 `23843` 的高收入仅来自 1 个订单，必须以橙色异常提示并在工具提示中展示订单数。

## 页面与交互

### 第 1 页：经营总览

- 问题：销售额、订单和客单价如何变化？完整月峰值出现在哪里？
- 视觉：5 张带上下文的 KPI 卡、月度销售折线、月度订单柱形、月度明细表。
- 交互：月份下拉筛选器过滤订单 KPI、两张趋势图和明细表；全周期取消率卡不受月份筛选影响，并在副标题中说明。

### 第 2 页：客户价值与留存

- 问题：复购价值是否集中？首购后的留存如何演化？
- 视觉：4 张上下文 KPI 卡、Cohort 留存矩阵、RFM 客户/收入占比分组条形图、客户明细表。
- 交互：RFM 客群下拉筛选器过滤 RFM 图和客户明细；Cohort 矩阵与全局 KPI 作为全体客户基准，不接受客群筛选。

### 第 3 页：市场、商品与取消

- 问题：主要跨境市场和商品是谁？取消率与市场规模如何共同解读？
- 视觉：4 张上下文 KPI 卡、跨境国家排名、商品排名、取消率散点、市场与商品证据表。
- 交互：国家下拉筛选器过滤国家排名、取消散点和市场明细；商品排名和商品明细保持全市场口径。

## 验收标准

- Power BI Desktop 可打开并刷新全部 CSV，不出现模型、DAX 或视觉错误。
- 三页均为 1920×1080，标题、卡片、筛选器和图表无裁切或滚动条。
- KPI 与 `results/day3_kpi_summary.json`、`day4_retention_summary.json`、`day5_rfm_summary.json` 对账。
- 每个筛选器至少驱动两个明确指定的视觉；被排除的视觉使用显式交互规则。
- 同一度量值跨页面保持同色；橙色只用于部分月、取消/集中度风险和单订单商品异常。
- 通过 PBIP/PBIR 验证、Power BI Desktop 重载和逐页截图复核。

## 交付边界

- 可版本控制的 Power BI Project：`powerbi/OnlineRetailAnalysis.pbip`、语义模型和 PBIR 报表定义。
- 如接收方明确要求单文件，可在 Power BI Desktop 中将 PBIP 另存为 `.pbix`；仓库不把二进制 `.pbix` 作为主要版本控制格式。
- 三页验收截图与简短使用说明。
- 完成后作为一个新的 Power BI 交付提交推送到现有 GitHub 仓库。

## Canonical design contract

```yaml
Design Brief:
  generated_by: powerbi-report-design
  contract_version: 1
  mode: greenfield
  design_identity:
    tone: "Corporate Cool 分析作品集：冷灰画布、白色卡片、深色文字、深蓝主指标、克制的金色对比和橙色风险提示"
    signature: "S12 Modular grid with consistent gutter：三页共用严格的 12 栏网格、32px 外边距、24px 间距和右上角页码标签"
  archetype: "Executive-to-analytical portfolio sequence"
  color_map:
    - { measure: "FactOrders[Total Revenue]", color: "#2F6BFF", tint: "#E6EEFF" }
    - { measure: "FactOrders[Order Count]", color: "#5B8CFF", tint: "#EAF0FF" }
    - { measure: "FactOrders[Average Order Value]", color: "#2F6BFF", tint: "#E6EEFF" }
    - { measure: "FactOrders[Identified Customers]", color: "#788B42", tint: "#EEF3E2" }
    - { measure: "MonthlyKPI[Monthly Revenue]", color: "#2F6BFF", tint: "#E6EEFF" }
    - { measure: "MonthlyKPI[Monthly Orders]", color: "#5B8CFF", tint: "#EAF0FF" }
    - { measure: "MonthlyKPI[Monthly Revenue MoM %]", color: "#D6A334", tint: "#FAF2D8" }
    - { measure: "DimCustomers[Repeat Purchase Rate]", color: "#2F6BFF", tint: "#E6EEFF" }
    - { measure: "DimCustomers[Repeat Customer Revenue Share]", color: "#2F6BFF", tint: "#E6EEFF" }
    - { measure: "DimCustomers[Champions Revenue Share]", color: "#D6A334", tint: "#FAF2D8" }
    - { measure: "DimCustomers[High Value At Risk Customers]", color: "#E8872B", tint: "#FCE9D7" }
    - { measure: "CohortRetention[Cohort Retention]", color: "#2F6BFF", tint: "#E6EEFF" }
    - { measure: "RFMSegments[Customer Share]", color: "#5B8CFF", tint: "#EAF0FF" }
    - { measure: "RFMSegments[Revenue Share]", color: "#D6A334", tint: "#FAF2D8" }
    - { measure: "CountrySummary[UK Revenue Share]", color: "#E8872B", tint: "#FCE9D7" }
    - { measure: "CountrySummary[Cross-Border Revenue]", color: "#2F6BFF", tint: "#E6EEFF" }
    - { measure: "CountrySummary[Country Revenue]", color: "#2F6BFF", tint: "#E6EEFF" }
    - { measure: "ProductSummary[Product Revenue]", color: "#2F6BFF", tint: "#E6EEFF" }
    - { measure: "ProductSummary[Broad Demand Product]", color: "#5B8CFF", tint: "#EAF0FF" }
    - { measure: "CancellationCountry[Cancellation Rate]", color: "#E8872B", tint: "#FCE9D7" }
  pages:
    - name: "经营总览"
      role: landing
      archetype: Executive
      layout_variant: B
      variant_rationale: "五个同等重要的经营 KPI 需要横向比较，月度销售额是主分析证据，订单量与月度明细提供规模和完整月语境。"
      page_background: "#F6F8FB"
      background_transparency: 0
      layout_summary: "顶部标题与月份筛选，第二行五卡 KPI，中部左宽右窄双图，底部为可筛选月度证据表。"
      layout_contract:
        canvas: { width: 1920, height: 1080, margin: 32, gutter: 24, snap: 8 }
        grid:
          columns: 12
          rows: 12
          regions:
            header:  [1, 1, 9, 2]
            filters: [9, 1, 13, 2]
            kpis:    [1, 2, 13, 4]
            trend:   [1, 4, 8, 10]
            orders:  [8, 4, 13, 10]
            detail:  [1, 10, 13, 13]
        placements:
          - id: page_title
            region: header
            kind: textbox
            text: "11 月创完整月销售峰值，12 月仅覆盖前 9 天"
          - id: month_slicer
            region: filters
            kind: slicer
            field_bindings: "DimMonth[month_label]"
            slicer_type: dropdown
          - { id: total_revenue_card, region: kpis, kind: cardVisual, purpose: "所选月份有效销售额是多少？", field_bindings: "FactOrders[Total Revenue]", color_strategy: measure_match, slot: 1, of: 5 }
          - { id: order_count_card, region: kpis, kind: cardVisual, purpose: "所选月份有效订单量是多少？", field_bindings: "FactOrders[Order Count]", color_strategy: measure_match, slot: 2, of: 5 }
          - { id: aov_card, region: kpis, kind: cardVisual, purpose: "所选月份客单价是多少？", field_bindings: "FactOrders[Average Order Value]", color_strategy: measure_match, slot: 3, of: 5 }
          - { id: customer_card, region: kpis, kind: cardVisual, purpose: "所选月份可识别客户数是多少？", field_bindings: "FactOrders[Identified Customers]", color_strategy: measure_match, slot: 4, of: 5 }
          - id: cancellation_card
            region: kpis
            kind: cardVisual
            purpose: "全观察期取消订单号率是多少？"
            field_bindings: "CancellationCountry[Cancellation Rate]"
            color_strategy: measure_match
            slot: 5
            of: 5
            insight_basis: "使用已取消订单号 3,836 / 全部可识别订单号 25,900；副标题注明不受月份筛选。"
          - id: revenue_trend
            region: trend
            kind: lineChart
            purpose: "完整月销售额如何变化，部分月应如何区分？"
            field_bindings:
              Category: "DimMonth[month_start]"
              Y: ["MonthlyKPI[Complete Month Revenue]", "MonthlyKPI[Partial Month Revenue]"]
            sort_policy: natural_order
            color_strategy: semantic
          - id: order_trend
            region: orders
            kind: columnChart
            purpose: "月度有效订单量是否与销售额同向变化？"
            field_bindings:
              Category: "DimMonth[month_start]"
              Y: "MonthlyKPI[Monthly Orders]"
              Legend: "DimMonth[period_status]"
            sort_policy: natural_order
            color_strategy: semantic
          - id: month_detail
            region: detail
            kind: tableEx
            purpose: "哪些月份贡献最高，环比与完整性如何？"
            field_bindings: ["DimMonth[month_label]", "MonthlyKPI[Monthly Revenue]", "MonthlyKPI[Monthly Orders]", "MonthlyKPI[Monthly Revenue MoM %]", "DimMonth[period_status]"]
            sort_policy: value_desc
            color_strategy: measure_match
        space_audit:
          content_cell_count: 132
          placed_cell_count: 132
          empty_cell_pct: 0
          unplaced_regions: []
          largest_region: { name: trend, pct_of_content: 31.8 }
          balance_rationale: "销售趋势获得最宽分析区，订单图保持足够标签宽度，底部明细表填满证据区；KPI 仅占两行。"
    - name: "客户价值与留存"
      role: detail
      archetype: Analytical
      layout_variant: B
      variant_rationale: "Cohort 矩阵需要最大可读面积，RFM 只含七类适合右侧分组条形图，客群筛选器以内联方式服务明细探索。"
      page_background: "#F6F8FB"
      background_transparency: 0
      layout_summary: "顶部标题与 RFM 筛选，四张全局客户 KPI，中部 Cohort 主矩阵与 RFM 对比，底部客户明细。"
      layout_contract:
        canvas: { width: 1920, height: 1080, margin: 32, gutter: 24, snap: 8 }
        grid:
          columns: 12
          rows: 12
          regions:
            header:  [1, 1, 9, 2]
            filters: [9, 1, 13, 2]
            kpis:    [1, 2, 13, 4]
            cohort:  [1, 4, 8, 10]
            rfm:     [8, 4, 13, 10]
            detail:  [1, 10, 13, 13]
        placements:
          - id: page_title
            region: header
            kind: textbox
            text: "复购客户贡献 93% 收入，Champions 收入高度集中"
          - id: segment_slicer
            region: filters
            kind: slicer
            field_bindings: "RFMSegments[rfm_segment]"
            slicer_type: dropdown
          - { id: repeat_rate_card, region: kpis, kind: cardVisual, purpose: "全体可识别客户中有多少发生复购？", field_bindings: "DimCustomers[Repeat Purchase Rate]", color_strategy: measure_match, slot: 1, of: 4 }
          - { id: repeat_revenue_card, region: kpis, kind: cardVisual, purpose: "复购客户贡献多少收入？", field_bindings: "DimCustomers[Repeat Customer Revenue Share]", color_strategy: measure_match, slot: 2, of: 4 }
          - { id: champions_share_card, region: kpis, kind: cardVisual, purpose: "Champions 贡献多少收入？", field_bindings: "DimCustomers[Champions Revenue Share]", color_strategy: measure_match, slot: 3, of: 4 }
          - { id: risk_customer_card, region: kpis, kind: cardVisual, purpose: "有多少高价值风险客户需要召回？", field_bindings: "DimCustomers[High Value At Risk Customers]", color_strategy: measure_match, slot: 4, of: 4 }
          - id: cohort_matrix
            region: cohort
            kind: matrix
            purpose: "不同首购月份的客户在后续各月留存如何？"
            field_bindings:
              Rows: "CohortRetention[cohort_month]"
              Columns: "CohortRetention[month_number]"
              Values: "CohortRetention[Cohort Retention]"
            sort_policy: natural_order
            color_strategy: gradient
          - id: rfm_mix
            region: rfm
            kind: barChart
            purpose: "各 RFM 客群的客户占比与收入占比是否匹配？"
            field_bindings:
              Category: "RFMSegments[rfm_segment]"
              Y: ["RFMSegments[Customer Share]", "RFMSegments[Revenue Share]"]
            sort_policy: category_asc
            color_strategy: unique
          - id: customer_detail
            region: detail
            kind: tableEx
            purpose: "所选客群中哪些客户最值得跟进？"
            field_bindings: ["DimCustomers[customer_key]", "DimCustomers[primary_country]", "DimCustomers[rfm_segment]", "DimCustomers[recency_days]", "DimCustomers[frequency_orders]", "DimCustomers[monetary_gbp]"]
            sort_policy: value_desc
            color_strategy: none
        space_audit:
          content_cell_count: 132
          placed_cell_count: 132
          empty_cell_pct: 0
          unplaced_regions: []
          largest_region: { name: cohort, pct_of_content: 31.8 }
          balance_rationale: "Cohort 矩阵需要七栏宽以避免单元格拥挤，RFM 图保留五栏显示完整标签，客户表提供三行高的筛选证据区。"
    - name: "市场、商品与取消"
      role: detail
      archetype: Comparative
      layout_variant: C
      variant_rationale: "跨境国家和商品都包含 8 个以上实体，采用排名优先的 Variant C 适配；取消率散点补充分母规模，避免只看比例。"
      page_background: "#F6F8FB"
      background_transparency: 0
      layout_summary: "顶部标题与国家筛选，四张风险/规模 KPI，中部三个等宽比较视觉，底部双证据表。"
      layout_contract:
        canvas: { width: 1920, height: 1080, margin: 32, gutter: 24, snap: 8 }
        grid:
          columns: 12
          rows: 12
          regions:
            header:  [1, 1, 9, 2]
            filters: [9, 1, 13, 2]
            kpis:    [1, 2, 13, 4]
            country: [1, 4, 5, 10]
            product: [5, 4, 9, 10]
            cancel:  [9, 4, 13, 10]
            detail:  [1, 10, 13, 13]
        placements:
          - id: page_title
            region: header
            kind: textbox
            text: "英国收入占比 84.6%，跨境与取消风险需并看规模"
          - id: country_slicer
            region: filters
            kind: slicer
            field_bindings: "DimCountry[country]"
            slicer_type: dropdown
          - { id: uk_share_card, region: kpis, kind: cardVisual, purpose: "英国贡献多少收入，集中度风险多大？", field_bindings: "CountrySummary[UK Revenue Share]", color_strategy: measure_match, slot: 1, of: 4 }
          - { id: cross_border_card, region: kpis, kind: cardVisual, purpose: "跨境市场贡献多少收入？", field_bindings: "CountrySummary[Cross-Border Revenue]", color_strategy: measure_match, slot: 2, of: 4 }
          - { id: cancellation_rate_card, region: kpis, kind: cardVisual, purpose: "全观察期取消订单号率是多少？", field_bindings: "CancellationCountry[Cancellation Rate]", color_strategy: measure_match, slot: 3, of: 4 }
          - { id: broad_product_card, region: kpis, kind: cardVisual, purpose: "哪个商品拥有最广泛的订单需求？", field_bindings: "ProductSummary[Broad Demand Product]", color_strategy: measure_match, slot: 4, of: 4 }
          - id: country_ranking
            region: country
            kind: barChart
            purpose: "英国以外哪些市场贡献最高收入？"
            field_bindings:
              Category: "CountrySummary[country]"
              Y: "CountrySummary[Country Revenue]"
            visual_filter: "CountrySummary[market_scope] = cross_border; Top 8 by Country Revenue"
            sort_policy: value_desc
            color_strategy: gradient
          - id: product_ranking
            region: product
            kind: barChart
            purpose: "哪些商品贡献最高收入，哪些只是单个大单异常？"
            field_bindings:
              Category: "ProductSummary[description]"
              Y: "ProductSummary[Product Revenue]"
              Tooltips: ["ProductSummary[stock_code]", "ProductSummary[order_count]", "ProductSummary[active_customers]"]
            visual_filter: "ProductSummary[product_type] = merchandise; Top 7 by Product Revenue"
            sort_policy: value_desc
            color_strategy: semantic
            insight_basis: "stock_code 23843 在 order_count = 1 时用橙色，其他商品保持蓝色。"
          - id: cancel_scatter
            region: cancel
            kind: scatterChart
            purpose: "取消率与可识别订单规模如何共同分布？"
            field_bindings:
              X: "CancellationCountry[Identifiable Orders]"
              Y: "CancellationCountry[Cancellation Rate]"
              Size: "CountrySummary[Country Revenue]"
              Details: "DimCountry[country]"
            visual_filter: "CancellationCountry[Identifiable Orders] >= 30"
            sort_policy: none
            color_strategy: semantic
          - id: market_detail
            region: detail
            kind: tableEx
            purpose: "所选国家的收入、订单、客户与取消证据是什么？"
            field_bindings: ["DimCountry[country]", "CountrySummary[Country Revenue]", "CountrySummary[order_count]", "CountrySummary[active_customers]", "CancellationCountry[Identifiable Orders]", "CancellationCountry[Cancelled Orders]", "CancellationCountry[Cancellation Rate]"]
            sort_policy: value_desc
            color_strategy: none
            slot: 1
            of: 2
          - id: product_detail
            region: detail
            kind: tableEx
            purpose: "头部商品的收入是否由广泛订单支撑？"
            field_bindings: ["ProductSummary[stock_code]", "ProductSummary[description]", "ProductSummary[Product Revenue]", "ProductSummary[order_count]", "ProductSummary[active_customers]"]
            sort_policy: value_desc
            color_strategy: none
            slot: 2
            of: 2
        space_audit:
          content_cell_count: 132
          placed_cell_count: 132
          empty_cell_pct: 0
          unplaced_regions: []
          largest_region: { name: detail, pct_of_content: 27.3 }
          balance_rationale: "三张等宽图分别回答市场、商品和取消问题；底部双表验证排名与异常，不让任何单一视觉吞噬页面。"
  interaction_pattern:
    drill_targets: []
    cross_filter_rules:
      - "Page 1 month_slicer -> total_revenue_card, order_count_card, aov_card, customer_card, revenue_trend, order_trend, month_detail: Filter"
      - "Page 1 month_slicer -> cancellation_card: None（取消数据仅有全周期汇总）"
      - "Page 2 segment_slicer -> rfm_mix, customer_detail: Filter"
      - "Page 2 segment_slicer -> cohort_matrix and four global KPI cards: None（保留全体客户基准）"
      - "Page 2 rfm_mix -> customer_detail: Filter"
      - "Page 3 country_slicer -> country_ranking, cancel_scatter, market_detail: Filter"
      - "Page 3 country_slicer -> product_ranking, product_detail, broad_product_card: None（商品汇总没有国家粒度）"
      - "Page 3 country_ranking <-> cancel_scatter: Highlight"
  accessibility:
    alt_text_strategy: "每个视觉使用“结论 + 图表结构 + 当前筛选口径”的内容化替代文本；表格说明默认排序字段。"
    contrast_notes: "正文 #1F2937 对 #F6F8FB/白色背景；蓝、金、橙均辅以标签、图形或说明文字，不仅依赖颜色。"
    tab_order: "每页按标题、筛选器、KPI 从左到右、主视觉从左到右、底部明细的阅读顺序。"
  theme:
    name: "Online Retail Portfolio Interactive"
    base: "powerbi-report-design assets/base.json adapted"
    palette: ["#2F6BFF", "#D6A334", "#E8872B", "#788B42", "#C75B7A"]
    canvas_background: "#F6F8FB"
    visual_background: "#FFFFFF"
    text_primary: "#1F2937"
    font_face: "Microsoft YaHei"
    safeguards: "保留 base.json 的 textbox 零内边距/无背景、cardVisual 卡片间距、table grow-to-fit、隐藏 visual header 和图表默认格式保护。"
    per_visual_overrides: "卡片使用白底、16px 圆角感与轻阴影；同度量值复用 color_map；矩阵使用蓝色顺序渐变；23843 与部分月使用橙色语义强调。"
    user_overrides: "不改变现有静态成品的冷灰/白/蓝/金/橙视觉语言，不引入品牌 Logo 或装饰图片。"
```

## Approval gate

Approve this report spec so I can start building?
