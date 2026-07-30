import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const repoDir = path.resolve(scriptDir, "..");
const reportDir = path.join(repoDir, "powerbi", "OnlineRetailAnalysis.Report");
const definitionDir = path.join(reportDir, "definition");
const pagesDir = path.join(definitionDir, "pages");
const resourcesDir = path.join(reportDir, "StaticResources", "RegisteredResources");

const VISUAL_SCHEMA =
  "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json";
const PAGE_SCHEMA =
  "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.3.0/schema.json";
const THEME_NAME = "OnlineRetailPortfolio-7e4c8a21.json";

const PAGE_IDS = {
  overview: "b8c5fb8d635f898326c6",
  customer: "5a3fd2c8e194b760ac31",
  market: "9e7b4c2d18f6a530bd42",
};

const COLORS = {
  blue: "#2F6BFF",
  blue2: "#5B8CFF",
  gold: "#D6A334",
  orange: "#E8872B",
  green: "#788B42",
  rose: "#C75B7A",
  page: "#F6F8FB",
  white: "#FFFFFF",
  text: "#1F2937",
  muted: "#667085",
  line: "#E5E7EB",
  grid: "#E7ECF3",
  tintBlue: "#E6EEFF",
  tintGold: "#FAF2D8",
  tintOrange: "#FCE9D7",
  tintGreen: "#EEF3E2",
};

const pageDefinitions = [
  {
    key: "overview",
    name: PAGE_IDS.overview,
    displayName: "经营总览",
  },
  {
    key: "customer",
    name: PAGE_IDS.customer,
    displayName: "客户价值与留存",
  },
  {
    key: "market",
    name: PAGE_IDS.market,
    displayName: "市场、商品与取消",
  },
];

function ensureDir(dir) {
  fs.mkdirSync(dir, { recursive: true });
}

function writeJson(filePath, value) {
  ensureDir(path.dirname(filePath));
  fs.writeFileSync(filePath, `${JSON.stringify(value, null, 2)}\n`, "utf8");
}

function stableId(value) {
  return crypto.createHash("sha1").update(value).digest("hex").slice(0, 20);
}

function filterId(value) {
  return `Filter${crypto.createHash("sha1").update(value).digest("hex").slice(0, 24)}`;
}

function expr(value) {
  return { expr: { Literal: { Value: value } } };
}

function bool(value) {
  return expr(value ? "true" : "false");
}

function num(value) {
  return expr(`${value}D`);
}

function integer(value) {
  return expr(`${value}L`);
}

function text(value) {
  return expr(`'${String(value).replaceAll("'", "''")}'`);
}

function fill(color) {
  return { solid: { color: text(color) } };
}

function column(table, property) {
  return {
    Column: {
      Expression: { SourceRef: { Entity: table } },
      Property: property,
    },
  };
}

function sourceColumn(alias, property) {
  return {
    Column: {
      Expression: { SourceRef: { Source: alias } },
      Property: property,
    },
  };
}

function measure(table, property) {
  return {
    Measure: {
      Expression: { SourceRef: { Entity: table } },
      Property: property,
    },
  };
}

function aggregation(table, property, aggregationFunction = 0) {
  return {
    Aggregation: {
      Expression: column(table, property),
      Function: aggregationFunction,
    },
  };
}

function sourceAggregation(alias, property, aggregationFunction = 0) {
  return {
    Aggregation: {
      Expression: sourceColumn(alias, property),
      Function: aggregationFunction,
    },
  };
}

function projection(field, queryRef, nativeQueryRef, active = false) {
  const result = { field, queryRef, nativeQueryRef };
  if (active) result.active = true;
  return result;
}

function columnProjection(table, property, label = property, active = false) {
  return projection(column(table, property), `${table}.${property}`, label, active);
}

function measureProjection(table, property, label = property) {
  return projection(measure(table, property), `${table}.${property}`, label);
}

function aggregationProjection(
  table,
  property,
  label,
  aggregationFunction = 0,
  queryRef = null,
) {
  const functionNames = {
    0: "Sum",
    1: "Average",
    2: "Count",
    3: "Min",
    4: "Max",
    5: "CountNonNull",
  };
  return projection(
    aggregation(table, property, aggregationFunction),
    queryRef ?? `${functionNames[aggregationFunction]}(${table}.${property})`,
    label,
  );
}

function role(projections) {
  return { projections };
}

function sortDefinition(field, direction = "Descending") {
  return {
    sort: [{ field, direction }],
    isDefaultSort: false,
  };
}

function visualPosition(x, y, width, height, order) {
  return {
    x,
    y,
    z: order * 1000,
    height,
    width,
    tabOrder: order * 1000,
  };
}

function containerObjects({
  title = null,
  subtitle = null,
  background = COLORS.white,
  border = true,
  padding = 12,
  radius = 16,
} = {}) {
  const result = {
    background: [
      {
        properties: {
          show: bool(background !== null),
          color: fill(background ?? COLORS.white),
          transparency: num(0),
        },
      },
    ],
    border: [
      {
        properties: {
          show: bool(border),
          color: fill(COLORS.line),
          radius: num(radius),
          width: num(1),
        },
      },
    ],
    padding: [
      {
        properties: {
          top: num(padding),
          bottom: num(padding),
          left: num(padding),
          right: num(padding),
        },
      },
    ],
    visualHeader: [{ properties: { show: bool(false) } }],
  };

  if (title) {
    result.title = [
      {
        properties: {
          show: bool(true),
          text: text(title),
          titleWrap: bool(true),
          fontFamily: text("Microsoft YaHei"),
          fontSize: num(14),
          bold: bool(true),
          fontColor: fill(COLORS.text),
          alignment: text("left"),
        },
      },
    ];
  }

  if (subtitle) {
    result.subTitle = [
      {
        properties: {
          show: bool(true),
          text: text(subtitle),
          titleWrap: bool(true),
          fontFamily: text("Microsoft YaHei"),
          fontSize: num(10),
          fontColor: fill(COLORS.muted),
          alignment: text("left"),
        },
      },
    ];
  }

  return result;
}

function staticTextVisual({
  pageKey,
  semanticId,
  value,
  x,
  y,
  width,
  height,
  order,
  fontSize = 24,
  color = COLORS.text,
  weight = "bold",
  align = "left",
}) {
  const name = stableId(`${pageKey}:${semanticId}`);
  return {
    name,
    json: {
      $schema: VISUAL_SCHEMA,
      name,
      position: visualPosition(x, y, width, height, order),
      visual: {
        visualType: "textbox",
        objects: {
          general: [
            {
              properties: {
                paragraphs: [
                  {
                    textRuns: [
                      {
                        value,
                        textStyle: {
                          fontFamily: "Microsoft YaHei",
                          fontSize: `${fontSize}px`,
                          fontWeight: weight,
                          color,
                        },
                      },
                    ],
                    horizontalTextAlignment: align,
                  },
                ],
              },
            },
          ],
        },
        visualContainerObjects: containerObjects({
          background: null,
          border: false,
          padding: 0,
          radius: 0,
        }),
      },
    },
  };
}

function slicerVisual({
  pageKey,
  semanticId,
  table,
  property,
  label,
  x,
  y,
  width,
  height,
  order,
}) {
  const name = stableId(`${pageKey}:${semanticId}`);
  return {
    name,
    json: {
      $schema: VISUAL_SCHEMA,
      name,
      position: visualPosition(x, y, width, height, order),
      visual: {
        visualType: "slicer",
        query: {
          queryState: {
            Values: {
              projections: [columnProjection(table, property, label)],
            },
          },
          sortDefinition: sortDefinition(column(table, property), "Ascending"),
        },
        objects: {
          data: [
            {
              properties: {
                mode: text("Dropdown"),
              },
            },
          ],
          header: [
            {
              properties: {
                show: bool(true),
                text: text(label),
                fontFamily: text("Microsoft YaHei"),
                textSize: num(12),
                bold: bool(true),
                fontColor: fill(COLORS.text),
                background: fill(COLORS.white),
                showRestatement: bool(true),
              },
            },
          ],
        },
        visualContainerObjects: containerObjects({
          title: null,
          subtitle: null,
          padding: 8,
          radius: 16,
        }),
      },
    },
  };
}

function cardVisual({
  pageKey,
  semanticId,
  table,
  property,
  label,
  color,
  x,
  y,
  width,
  height,
  order,
  displayUnits = 1,
  precision = 0,
}) {
  const name = stableId(`${pageKey}:${semanticId}`);
  return {
    name,
    json: {
      $schema: VISUAL_SCHEMA,
      name,
      position: visualPosition(x, y, width, height, order),
      visual: {
        visualType: "cardVisual",
        query: {
          queryState: {
            Data: {
              projections: [measureProjection(table, property, label)],
            },
          },
        },
        objects: {
          value: [
            {
              properties: {
                show: bool(true),
                fontFamily: text("Microsoft YaHei"),
                fontSize: num(28),
                bold: bool(true),
                fontColor: fill(color),
                horizontalAlignment: text("left"),
                labelDisplayUnits: num(displayUnits),
                labelPrecision: integer(precision),
              },
              selector: { id: "default" },
            },
          ],
          label: [
            {
              properties: {
                show: bool(true),
                text: text(label),
                fontFamily: text("Microsoft YaHei"),
                fontSize: num(12),
                bold: bool(false),
                fontColor: fill(COLORS.muted),
                position: text("belowValue"),
                horizontalAlignment: text("left"),
                textWrap: bool(true),
              },
              selector: { id: "default" },
            },
          ],
          accentBar: [
            {
              properties: {
                show: bool(true),
                position: text("Left"),
                color: fill(color),
                transparency: num(0),
                width: num(4),
              },
              selector: { id: "default" },
            },
          ],
          outline: [
            {
              properties: {
                show: bool(false),
              },
              selector: { id: "default" },
            },
          ],
          padding: [
            {
              properties: {
                paddingUniform: integer(0),
              },
              selector: { id: "default" },
            },
          ],
          layout: [
            {
              properties: {
                paddingUniform: integer(12),
                rectangleRoundedCurve: integer(16),
                style: text("Cards"),
              },
              selector: { id: "default" },
            },
          ],
          spacing: [
            {
              properties: {
                verticalSpacing: integer(4),
              },
              selector: { id: "default" },
            },
          ],
        },
        visualContainerObjects: containerObjects({
          padding: 8,
          radius: 16,
        }),
      },
    },
  };
}

function chartObjects({
  seriesColors = [],
  showLegend = true,
  showLabels = false,
  barColorRule = null,
  orientation = "category",
  valueDisplayUnits = null,
  valuePrecision = 0,
  labelDisplayUnits = null,
  labelPrecision = 0,
} = {}) {
  const dataPoint = seriesColors.map(({ queryRef, color }) => ({
    properties: { fill: fill(color) },
    selector: { metadata: queryRef },
  }));

  if (barColorRule) {
    dataPoint.length = 0;
    dataPoint.push(
      {
        properties: {
          defaultColor: fill(COLORS.blue),
        },
      },
      {
        properties: {
          fill: fill(COLORS.orange),
        },
        selector: {
          data: [
            {
              scopeId: {
                Comparison: {
                  ComparisonKind: 0,
                  Left: column(barColorRule.table, barColorRule.category),
                  Right: {
                    Literal: { Value: `'${barColorRule.categoryValue}'` },
                  },
                },
              },
            },
          ],
        },
      },
    );
  }

  const categoryAxisProperties = {
    show: bool(true),
    fontFamily: text("Microsoft YaHei"),
    fontSize: num(10),
    labelColor: fill(COLORS.muted),
    showAxisTitle: bool(false),
    concatenateLabels: bool(false),
  };

  const valueAxisProperties = {
    show: bool(true),
    start: num(0),
    fontFamily: text("Microsoft YaHei"),
    fontSize: num(10),
    labelColor: fill(COLORS.muted),
    showAxisTitle: bool(false),
    gridlineShow: bool(true),
    gridlineColor: fill(COLORS.grid),
    gridlineThickness: num(1),
    gridlineStyle: text("dotted"),
  };

  if (orientation === "bar") {
    categoryAxisProperties.maxMarginFactor = integer(38);
    categoryAxisProperties.innerPadding = integer(24);
    valueAxisProperties.labelDisplayUnits = num(valueDisplayUnits ?? 1000);
    valueAxisProperties.labelPrecision = integer(valuePrecision);
  }

  return {
    categoryAxis: [{ properties: categoryAxisProperties }],
    valueAxis: [{ properties: valueAxisProperties }],
    legend: [
      {
        properties: {
          show: bool(showLegend),
          position: text("Top"),
          showTitle: bool(false),
          fontFamily: text("Microsoft YaHei"),
          fontSize: num(10),
          labelColor: fill(COLORS.muted),
        },
      },
    ],
    labels: [
      {
        properties: {
          show: bool(showLabels),
          fontFamily: text("Microsoft YaHei"),
          fontSize: num(9),
          color: fill(COLORS.text),
          labelPosition: text("OutsideEnd"),
          labelDisplayUnits: num(labelDisplayUnits ?? 1000),
          labelPrecision: integer(labelPrecision),
        },
      },
    ],
    dataPoint,
  };
}

function cartesianVisual({
  pageKey,
  semanticId,
  visualType,
  roles,
  title,
  subtitle,
  x,
  y,
  width,
  height,
  order,
  sort = null,
  seriesColors = [],
  showLegend = true,
  showLabels = false,
  line = false,
  barColorRule = null,
  filters = [],
  valueDisplayUnits = null,
  valuePrecision = 0,
  labelDisplayUnits = null,
  labelPrecision = 0,
}) {
  const name = stableId(`${pageKey}:${semanticId}`);
  const objects = chartObjects({
    seriesColors,
    showLegend,
    showLabels,
    barColorRule,
    valueDisplayUnits,
    valuePrecision,
    labelDisplayUnits,
    labelPrecision,
    orientation:
      visualType === "barChart" || visualType === "clusteredBarChart"
        ? "bar"
        : "category",
  });

  if (line) {
    objects.lineStyles = [
      {
        properties: {
          strokeShow: bool(true),
          strokeWidth: num(3),
          showMarker: bool(true),
          markerShape: text("circle"),
          markerSize: num(7),
          lineChartType: text("linear"),
        },
      },
    ];
  }

  const query = { queryState: roles };
  if (sort) query.sortDefinition = sort;

  const visual = {
    visualType,
    query,
    objects,
    visualContainerObjects: containerObjects({
      title,
      subtitle,
      padding: 12,
      radius: 16,
    }),
  };
  const json = {
    $schema: VISUAL_SCHEMA,
    name,
    position: visualPosition(x, y, width, height, order),
    visual,
  };
  if (filters.length) json.filterConfig = { filters };

  return {
    name,
    json,
  };
}

function tableVisual({
  pageKey,
  semanticId,
  projections,
  title,
  x,
  y,
  width,
  height,
  order,
  sort = null,
  filters = [],
}) {
  const name = stableId(`${pageKey}:${semanticId}`);
  const query = {
    queryState: {
      Values: role(projections),
    },
  };
  if (sort) query.sortDefinition = sort;

  const visual = {
    visualType: "tableEx",
    query,
    objects: {
      columnHeaders: [
        {
          properties: {
            fontFamily: text("Microsoft YaHei"),
            fontSize: num(10),
            bold: bool(true),
            fontColor: fill(COLORS.text),
            backColor: fill("#EEF2F7"),
            autoSizeColumnWidth: bool(true),
            columnAdjustment: text("growToFit"),
            wordWrap: bool(true),
          },
        },
      ],
      values: [
        {
          properties: {
            fontFamily: text("Microsoft YaHei"),
            fontSize: num(9),
            fontColorPrimary: fill(COLORS.text),
            fontColorSecondary: fill(COLORS.text),
            backColorPrimary: fill(COLORS.white),
            backColorSecondary: fill("#F8FAFC"),
            wordWrap: bool(false),
          },
        },
      ],
      grid: [
        {
          properties: {
            gridVertical: bool(false),
            gridHorizontal: bool(true),
            gridHorizontalColor: fill(COLORS.grid),
            gridHorizontalWeight: num(1),
            rowPadding: num(3),
            textSize: num(9),
          },
        },
      ],
      total: [
        {
          properties: {
            fontFamily: text("Microsoft YaHei"),
            fontSize: num(9),
            bold: bool(true),
            fontColor: fill(COLORS.text),
            backColor: fill("#EEF2F7"),
          },
        },
      ],
    },
    visualContainerObjects: containerObjects({
      title,
      padding: 8,
      radius: 16,
    }),
  };
  const json = {
    $schema: VISUAL_SCHEMA,
    name,
    position: visualPosition(x, y, width, height, order),
    visual,
  };
  if (filters.length) json.filterConfig = { filters };

  return {
    name,
    json,
  };
}

function matrixVisual({
  pageKey,
  semanticId,
  rows,
  columns,
  values,
  title,
  subtitle,
  x,
  y,
  width,
  height,
  order,
  gradient = null,
  sort = null,
  filters = [],
}) {
  const name = stableId(`${pageKey}:${semanticId}`);
  const objects = {
    columnHeaders: [
      {
        properties: {
          fontFamily: text("Microsoft YaHei"),
          fontSize: num(10),
          bold: bool(true),
          fontColor: fill(COLORS.text),
          backColor: fill("#EEF2F7"),
          autoSizeColumnWidth: bool(true),
          columnAdjustment: text("growToFit"),
          alignment: text("Center"),
          wordWrap: bool(true),
        },
      },
    ],
    rowHeaders: [
      {
        properties: {
          fontFamily: text("Microsoft YaHei"),
          fontSize: num(10),
          bold: bool(true),
          fontColor: fill(COLORS.text),
          backColor: fill(COLORS.white),
          stepped: bool(false),
          wordWrap: bool(false),
        },
      },
    ],
    values: [
      {
        properties: {
          fontFamily: text("Microsoft YaHei"),
          fontSize: num(9),
          fontColorPrimary: fill(COLORS.text),
          fontColorSecondary: fill(COLORS.text),
          backColorPrimary: fill(COLORS.white),
          backColorSecondary: fill(COLORS.white),
          wordWrap: bool(false),
        },
      },
    ],
    grid: [
      {
        properties: {
          gridVertical: bool(true),
          gridVerticalColor: fill(COLORS.grid),
          gridVerticalWeight: num(1),
          gridHorizontal: bool(true),
          gridHorizontalColor: fill(COLORS.grid),
          gridHorizontalWeight: num(1),
          rowPadding: num(4),
          textSize: num(9),
        },
      },
    ],
  };

  if (gradient) {
    objects.values.push({
      properties: {
        backColor: {
          solid: {
            color: {
              expr: {
                FillRule: {
                  Input: measure(gradient.table, gradient.measure),
                  FillRule: {
                    linearGradient2: {
                      min: {
                        color: { Literal: { Value: `'${gradient.min}'` } },
                      },
                      max: {
                        color: { Literal: { Value: `'${gradient.max}'` } },
                      },
                      nullColoringStrategy: {
                        strategy: { Literal: { Value: "'noColor'" } },
                      },
                    },
                  },
                },
              },
            },
          },
        },
      },
      selector: {
        data: [{ dataViewWildcard: { matchingOption: 1 } }],
        metadata: `${gradient.table}.${gradient.measure}`,
      },
    });
  }

  const queryState = {
    Rows: role(rows),
    Values: role(values),
  };
  if (columns.length) queryState.Columns = role(columns);
  const query = { queryState };
  if (sort) query.sortDefinition = sort;

  const visual = {
    visualType: "pivotTable",
    query,
    objects,
    visualContainerObjects: containerObjects({
      title,
      subtitle,
      padding: 8,
      radius: 16,
    }),
  };
  const json = {
    $schema: VISUAL_SCHEMA,
    name,
    position: visualPosition(x, y, width, height, order),
    visual,
  };
  if (filters.length) json.filterConfig = { filters };

  return {
    name,
    json,
  };
}

function scatterVisual({
  pageKey,
  semanticId,
  title,
  subtitle,
  x,
  y,
  width,
  height,
  order,
  filters = [],
}) {
  const name = stableId(`${pageKey}:${semanticId}`);
  const visual = {
    visualType: "scatterChart",
    query: {
      queryState: {
        Category: role([
          columnProjection("DimCountry", "country", "国家", true),
        ]),
        X: role([
          measureProjection(
            "CancellationCountry",
            "Identifiable Orders",
            "可识别订单",
          ),
        ]),
        Y: role([
          measureProjection(
            "CancellationCountry",
            "Cancellation Rate",
            "取消率",
          ),
        ]),
        Size: role([
          measureProjection("CountrySummary", "Country Revenue", "销售额"),
        ]),
        Tooltips: role([
          measureProjection(
            "CancellationCountry",
            "Cancelled Orders",
            "取消订单",
          ),
        ]),
      },
    },
    objects: {
      dataPoint: [
        {
          properties: {
            defaultColor: fill(COLORS.orange),
          },
        },
      ],
      bubbles: [
        {
          properties: {
            bubbleSize: integer(30),
            markerRangeType: text("magnitude"),
            preventOverflow: bool(true),
            markerShape: text("circle"),
          },
        },
      ],
      colorBorder: [{ properties: { show: bool(true) } }],
      categoryAxis: [
        {
          properties: {
            show: bool(true),
            start: num(0),
            fontFamily: text("Microsoft YaHei"),
            fontSize: num(9),
            labelColor: fill(COLORS.muted),
            showAxisTitle: bool(true),
            titleText: text("可识别订单数"),
            titleFontFamily: text("Microsoft YaHei"),
            titleFontSize: num(10),
            titleColor: fill(COLORS.muted),
            gridlineShow: bool(true),
            gridlineColor: fill(COLORS.grid),
            gridlineStyle: text("dotted"),
          },
        },
      ],
      valueAxis: [
        {
          properties: {
            show: bool(true),
            start: num(0),
            fontFamily: text("Microsoft YaHei"),
            fontSize: num(9),
            labelColor: fill(COLORS.muted),
            labelDisplayUnits: num(0),
            labelPrecision: integer(1),
            showAxisTitle: bool(true),
            titleText: text("取消率"),
            titleFontFamily: text("Microsoft YaHei"),
            titleFontSize: num(10),
            titleColor: fill(COLORS.muted),
            gridlineShow: bool(true),
            gridlineColor: fill(COLORS.grid),
            gridlineStyle: text("dotted"),
          },
        },
      ],
      categoryLabels: [
        {
          properties: {
            show: bool(true),
            fontFamily: text("Microsoft YaHei"),
            fontSize: num(8),
            color: fill(COLORS.text),
          },
        },
      ],
      legend: [{ properties: { show: bool(false) } }],
    },
    visualContainerObjects: containerObjects({
      title,
      subtitle,
      padding: 12,
      radius: 16,
    }),
  };
  const json = {
    $schema: VISUAL_SCHEMA,
    name,
    position: visualPosition(x, y, width, height, order),
    visual,
  };
  if (filters.length) json.filterConfig = { filters };

  return {
    name,
    json,
  };
}

function categoricalFilter({
  key,
  table,
  property,
  value,
  alias = "f",
}) {
  return {
    name: filterId(key),
    field: column(table, property),
    type: "Categorical",
    filter: {
      Version: 2,
      From: [{ Name: alias, Entity: table, Type: 0 }],
      Where: [
        {
          Condition: {
            In: {
              Expressions: [sourceColumn(alias, property)],
              Values: [[{ Literal: { Value: `'${value}'` } }]],
            },
          },
        },
      ],
    },
    howCreated: "User",
  };
}

function advancedMinimumFilter({
  key,
  table,
  property,
  minimum,
  alias = "f",
}) {
  return {
    name: filterId(key),
    field: column(table, property),
    type: "Advanced",
    filter: {
      Version: 2,
      From: [{ Name: alias, Entity: table, Type: 0 }],
      Where: [
        {
          Condition: {
            Comparison: {
              ComparisonKind: 2,
              Left: sourceColumn(alias, property),
              Right: { Literal: { Value: `${minimum}D` } },
            },
          },
        },
      ],
    },
    howCreated: "User",
  };
}

function topNFilter({
  key,
  table,
  category,
  orderBy,
  top,
  alias = "t",
}) {
  return {
    name: filterId(key),
    field: column(table, category),
    type: "TopN",
    filter: {
      Version: 2,
      From: [
        {
          Name: "subquery",
          Expression: {
            Subquery: {
              Query: {
                Version: 2,
                From: [{ Name: alias, Entity: table, Type: 0 }],
                Select: [
                  {
                    Column: sourceColumn(alias, category).Column,
                    Name: "field",
                  },
                ],
                OrderBy: [
                  {
                    Direction: 2,
                    Expression: sourceAggregation(alias, orderBy, 0),
                  },
                ],
                Top: top,
              },
            },
          },
          Type: 2,
        },
        { Name: alias, Entity: table, Type: 0 },
      ],
      Where: [
        {
          Condition: {
            In: {
              Expressions: [sourceColumn(alias, category)],
              Table: { SourceRef: { Source: "subquery" } },
            },
          },
        },
      ],
    },
    howCreated: "User",
  };
}

function writeVisuals(pageKey, visuals) {
  const pageId = PAGE_IDS[pageKey];
  const pageDir = path.join(pagesDir, pageId);
  const visualsDir = path.join(pageDir, "visuals");
  const resolvedPageDir = path.resolve(pageDir);
  const resolvedVisualsDir = path.resolve(visualsDir);
  if (!resolvedVisualsDir.startsWith(`${resolvedPageDir}${path.sep}`)) {
    throw new Error(`Unsafe visuals path: ${resolvedVisualsDir}`);
  }

  if (fs.existsSync(resolvedVisualsDir)) {
    fs.rmSync(resolvedVisualsDir, { recursive: true, force: true });
  }
  ensureDir(resolvedVisualsDir);

  for (const visual of visuals) {
    writeJson(
      path.join(resolvedVisualsDir, visual.name, "visual.json"),
      visual.json,
    );
  }

  return Object.fromEntries(visuals.map((visual) => [visual.name, visual]));
}

function basePage(page) {
  return {
    $schema: PAGE_SCHEMA,
    name: page.name,
    displayName: page.displayName,
    displayOption: "FitToPage",
    height: 1080,
    width: 1920,
    objects: {
      background: [
        {
          properties: {
            color: fill(COLORS.page),
            transparency: num(0),
          },
        },
      ],
      outspace: [
        {
          properties: {
            color: fill("#E9EEF5"),
            transparency: num(0),
          },
        },
      ],
    },
  };
}

function writeBase() {
  ensureDir(pagesDir);
  ensureDir(resourcesDir);

  const reportJson = {
    $schema:
      "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/1.2.0/schema.json",
    themeCollection: {
      baseTheme: {
        name: "CY24SU10",
        reportVersionAtImport: "5.61",
        type: "SharedResources",
      },
      customTheme: {
        name: THEME_NAME,
        reportVersionAtImport: "5.73",
        type: "RegisteredResources",
      },
    },
    layoutOptimization: "None",
    objects: {
      section: [
        {
          properties: {
            verticalAlignment: text("Top"),
          },
        },
      ],
    },
    resourcePackages: [
      {
        name: "SharedResources",
        type: "SharedResources",
        items: [
          {
            name: "CY24SU10",
            path: "BaseThemes/CY24SU10.json",
            type: "BaseTheme",
          },
        ],
      },
      {
        name: "RegisteredResources",
        type: "RegisteredResources",
        items: [
          {
            name: THEME_NAME,
            path: THEME_NAME,
            type: "CustomTheme",
          },
        ],
      },
    ],
    settings: {
      useStylableVisualContainerHeader: true,
      defaultDrillFilterOtherVisuals: true,
      allowChangeFilterTypes: true,
      useEnhancedTooltips: true,
      useDefaultAggregateDisplayName: true,
    },
  };

  const theme = {
    $schema: "reportThemeSchema-2.154.json",
    name: THEME_NAME,
    dataColors: [
      COLORS.blue,
      COLORS.gold,
      COLORS.orange,
      COLORS.green,
      COLORS.rose,
      COLORS.blue2,
      "#3E7CB1",
      "#8B5CF6",
      "#0F766E",
      "#A65D57",
    ],
    good: COLORS.green,
    neutral: COLORS.gold,
    bad: COLORS.orange,
    maximum: COLORS.blue,
    center: COLORS.gold,
    minimum: COLORS.tintBlue,
    null: "#D0D5DD",
    foreground: COLORS.text,
    foregroundNeutralSecondary: COLORS.muted,
    foregroundNeutralTertiary: "#98A2B3",
    background: COLORS.white,
    backgroundNeutral: COLORS.page,
    backgroundLight: "#EEF2F7",
    tableAccent: COLORS.blue,
    textClasses: {
      callout: {
        fontSize: 28,
        fontFace: "Microsoft YaHei",
        color: COLORS.text,
      },
      title: {
        fontSize: 12,
        fontFace: "Microsoft YaHei",
        color: COLORS.text,
      },
      header: {
        fontSize: 12,
        fontFace: "Microsoft YaHei",
        color: COLORS.text,
      },
      label: {
        fontSize: 10,
        fontFace: "Microsoft YaHei",
        color: COLORS.text,
      },
    },
    visualStyles: {
      tableEx: {
        "*": {
          columnHeaders: [
            {
              autoSizeColumnWidth: true,
              columnAdjustment: "growToFit",
            },
          ],
        },
      },
      pivotTable: {
        "*": {
          columnHeaders: [
            {
              autoSizeColumnWidth: true,
              columnAdjustment: "growToFit",
            },
          ],
        },
      },
    },
  };

  writeJson(path.join(definitionDir, "report.json"), reportJson);
  writeJson(path.join(resourcesDir, THEME_NAME), theme);
  writeJson(path.join(pagesDir, "pages.json"), {
    $schema:
      "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
    pageOrder: pageDefinitions.map((page) => page.name),
    activePageName: PAGE_IDS.overview,
  });

  for (const page of pageDefinitions) {
    writeJson(path.join(pagesDir, page.name, "page.json"), basePage(page));
  }
}

function headerVisuals(pageKey, title, pageNumber, slicer) {
  return [
    staticTextVisual({
      pageKey,
      semanticId: "page_title",
      value: title,
      x: 32,
      y: 32,
      width: 1040,
      height: 64,
      order: 1,
      fontSize: 28,
    }),
    staticTextVisual({
      pageKey,
      semanticId: "page_tag",
      value: `${pageNumber} / 03`,
      x: 1096,
      y: 40,
      width: 160,
      height: 48,
      order: 2,
      fontSize: 18,
      color: COLORS.muted,
      weight: "normal",
      align: "right",
    }),
    slicerVisual({
      pageKey,
      semanticId: slicer.semanticId,
      table: slicer.table,
      property: slicer.property,
      label: slicer.label,
      x: 1280,
      y: 32,
      width: 608,
      height: 80,
      order: 3,
    }),
  ];
}

function buildOverview() {
  const pageKey = "overview";
  const visuals = headerVisuals(
    pageKey,
    "11 月创完整月销售峰值，12 月仅覆盖前 9 天",
    "01",
    {
      semanticId: "month_slicer",
      table: "DimMonth",
      property: "month_label",
      label: "月份",
    },
  );

  const cardXs = [32, 408, 784, 1160, 1536];
  visuals.push(
    cardVisual({
      pageKey,
      semanticId: "total_revenue_card",
      table: "FactOrders",
      property: "Total Revenue",
      label: "有效销售额",
      color: COLORS.blue,
      x: cardXs[0],
      y: 120,
      width: 352,
      height: 152,
      order: 4,
      displayUnits: 1000000,
      precision: 2,
    }),
    cardVisual({
      pageKey,
      semanticId: "order_count_card",
      table: "FactOrders",
      property: "Order Count",
      label: "有效订单数",
      color: COLORS.blue2,
      x: cardXs[1],
      y: 120,
      width: 352,
      height: 152,
      order: 5,
    }),
    cardVisual({
      pageKey,
      semanticId: "aov_card",
      table: "FactOrders",
      property: "Average Order Value",
      label: "平均客单价",
      color: COLORS.blue,
      x: cardXs[2],
      y: 120,
      width: 352,
      height: 152,
      order: 6,
      precision: 0,
    }),
    cardVisual({
      pageKey,
      semanticId: "customer_card",
      table: "FactOrders",
      property: "Identified Customers",
      label: "可识别客户数",
      color: COLORS.green,
      x: cardXs[3],
      y: 120,
      width: 352,
      height: 152,
      order: 7,
    }),
    cardVisual({
      pageKey,
      semanticId: "cancellation_card",
      table: "CancellationCountry",
      property: "Cancellation Rate",
      label: "全周期取消率 · 不受月份筛选",
      color: COLORS.orange,
      x: cardXs[4],
      y: 120,
      width: 352,
      height: 152,
      order: 8,
      precision: 1,
    }),
  );

  visuals.push(
    cartesianVisual({
      pageKey,
      semanticId: "revenue_trend",
      visualType: "lineChart",
      roles: {
        Category: role([
          columnProjection("DimMonth", "month_start", "月份", true),
        ]),
        Y: role([
          measureProjection(
            "MonthlyKPI",
            "Complete Month Revenue",
            "完整月销售额",
          ),
          measureProjection(
            "MonthlyKPI",
            "Partial Month Revenue",
            "部分月销售额",
          ),
        ]),
      },
      title: "月度销售额趋势",
      subtitle: "橙色点代表仅覆盖 12 月前 9 天的部分月",
      x: 32,
      y: 296,
      width: 1080,
      height: 512,
      order: 9,
      sort: sortDefinition(column("DimMonth", "month_start"), "Ascending"),
      seriesColors: [
        { queryRef: "MonthlyKPI.Complete Month Revenue", color: COLORS.blue },
        {
          queryRef: "MonthlyKPI.Partial Month Revenue",
          color: COLORS.orange,
        },
      ],
      showLegend: true,
      showLabels: false,
      line: true,
    }),
    cartesianVisual({
      pageKey,
      semanticId: "order_trend",
      visualType: "clusteredColumnChart",
      roles: {
        Category: role([
          columnProjection("DimMonth", "month_start", "月份", true),
        ]),
        Y: role([
          measureProjection(
            "MonthlyKPI",
            "Complete Month Orders",
            "完整月订单",
          ),
          measureProjection(
            "MonthlyKPI",
            "Partial Month Orders",
            "部分月订单",
          ),
        ]),
      },
      title: "月度有效订单",
      subtitle: "订单量与销售额同向上升，12 月为部分月",
      x: 1136,
      y: 296,
      width: 752,
      height: 512,
      order: 10,
      sort: sortDefinition(column("DimMonth", "month_start"), "Ascending"),
      seriesColors: [
        { queryRef: "MonthlyKPI.Complete Month Orders", color: COLORS.blue2 },
        {
          queryRef: "MonthlyKPI.Partial Month Orders",
          color: COLORS.orange,
        },
      ],
      showLegend: true,
      showLabels: false,
    }),
  );

  visuals.push(
    tableVisual({
      pageKey,
      semanticId: "month_detail",
      projections: [
        columnProjection("DimMonth", "month_label", "月份"),
        columnProjection("MonthlyKPI", "revenue_gbp", "销售额"),
        columnProjection("MonthlyKPI", "order_count", "订单数"),
        columnProjection("MonthlyKPI", "revenue_change_rate", "环比"),
        columnProjection("DimMonth", "period_status", "期间状态"),
      ],
      title: "月度证据表",
      x: 32,
      y: 832,
      width: 1856,
      height: 216,
      order: 11,
      sort: sortDefinition(column("DimMonth", "month_start"), "Descending"),
    }),
  );

  const byId = writeVisuals(pageKey, visuals);
  const page = basePage(pageDefinitions[0]);
  page.visualInteractions = [
    {
      source: stableId(`${pageKey}:month_slicer`),
      target: stableId(`${pageKey}:cancellation_card`),
      type: "NoFilter",
    },
  ];
  writeJson(path.join(pagesDir, PAGE_IDS[pageKey], "page.json"), page);
  return byId;
}

function buildCustomer() {
  const pageKey = "customer";
  const visuals = headerVisuals(
    pageKey,
    "复购客户贡献 93% 收入，Champions 收入高度集中",
    "02",
    {
      semanticId: "segment_slicer",
      table: "RFMSegments",
      property: "rfm_segment",
      label: "RFM 客群",
    },
  );

  const cardSpecs = [
    {
      semanticId: "repeat_rate_card",
      property: "Repeat Purchase Rate",
      label: "复购客户占比",
      color: COLORS.blue,
      x: 32,
      width: 440,
      precision: 1,
    },
    {
      semanticId: "repeat_revenue_card",
      property: "Repeat Customer Revenue Share",
      label: "复购客户收入占比",
      color: COLORS.blue,
      x: 496,
      width: 440,
      precision: 1,
    },
    {
      semanticId: "champions_share_card",
      property: "Champions Revenue Share",
      label: "Champions 收入占比",
      color: COLORS.gold,
      x: 960,
      width: 440,
      precision: 1,
    },
    {
      semanticId: "risk_customer_card",
      property: "High Value At Risk Customers",
      label: "高价值风险客户",
      color: COLORS.orange,
      x: 1424,
      width: 464,
      precision: 0,
    },
  ];

  cardSpecs.forEach((spec, index) => {
    visuals.push(
      cardVisual({
        pageKey,
        table: "DimCustomers",
        y: 120,
        height: 152,
        order: 4 + index,
        displayUnits: 1,
        ...spec,
      }),
    );
  });

  visuals.push(
    matrixVisual({
      pageKey,
      semanticId: "cohort_matrix",
      rows: [
        columnProjection("CohortRetention", "cohort_month", "首购月份"),
      ],
      columns: [
        columnProjection("CohortRetention", "month_number", "第 N 月"),
      ],
      values: [
        measureProjection(
          "CohortRetention",
          "Cohort Retention",
          "留存率",
        ),
      ],
      title: "Cohort 月度留存矩阵",
      subtitle: "颜色越深表示留存越高；该基准不受 RFM 客群筛选",
      x: 32,
      y: 296,
      width: 1080,
      height: 512,
      order: 8,
      gradient: {
        table: "CohortRetention",
        measure: "Cohort Retention",
        min: COLORS.tintBlue,
        max: COLORS.blue,
      },
    }),
    cartesianVisual({
      pageKey,
      semanticId: "rfm_mix",
      visualType: "clusteredBarChart",
      roles: {
        Category: role([
          columnProjection("RFMSegments", "rfm_segment", "RFM 客群", true),
        ]),
        Y: role([
          measureProjection("RFMSegments", "Customer Share", "客户占比"),
          measureProjection("RFMSegments", "Revenue Share", "收入占比"),
        ]),
      },
      title: "RFM 客群结构",
      subtitle: "比较客群规模与收入贡献是否匹配",
      x: 1136,
      y: 296,
      width: 752,
      height: 512,
      order: 9,
      sort: sortDefinition(
        column("RFMSegments", "segment_sort_order"),
        "Ascending",
      ),
      seriesColors: [
        { queryRef: "RFMSegments.Customer Share", color: COLORS.blue2 },
        { queryRef: "RFMSegments.Revenue Share", color: COLORS.gold },
      ],
      showLegend: true,
      showLabels: true,
      valueDisplayUnits: 1,
      valuePrecision: 0,
      labelDisplayUnits: 1,
      labelPrecision: 1,
    }),
  );

  visuals.push(
    tableVisual({
      pageKey,
      semanticId: "customer_detail",
      projections: [
        columnProjection("DimCustomers", "customer_key", "客户标识"),
        columnProjection("DimCustomers", "primary_country", "主要国家"),
        columnProjection("DimCustomers", "rfm_segment", "RFM 客群"),
        columnProjection("DimCustomers", "recency_days", "最近购买天数"),
        columnProjection("DimCustomers", "frequency_orders", "订单频次"),
        columnProjection("DimCustomers", "monetary_gbp", "累计收入"),
      ],
      title: "客户证据表 · 按累计收入降序",
      x: 32,
      y: 832,
      width: 1856,
      height: 216,
      order: 10,
      sort: sortDefinition(
        column("DimCustomers", "monetary_gbp"),
        "Descending",
      ),
    }),
  );

  writeVisuals(pageKey, visuals);
  const page = basePage(pageDefinitions[1]);
  const slicerId = stableId(`${pageKey}:segment_slicer`);
  page.visualInteractions = [
    "repeat_rate_card",
    "repeat_revenue_card",
    "champions_share_card",
    "risk_customer_card",
    "cohort_matrix",
  ].map((target) => ({
    source: slicerId,
    target: stableId(`${pageKey}:${target}`),
    type: "NoFilter",
  }));
  writeJson(path.join(pagesDir, PAGE_IDS[pageKey], "page.json"), page);
}

function buildMarket() {
  const pageKey = "market";
  const visuals = headerVisuals(
    pageKey,
    "英国收入占比 84.6%，跨境与取消风险需并看规模",
    "03",
    {
      semanticId: "country_slicer",
      table: "DimCountry",
      property: "country",
      label: "国家 / 地区",
    },
  );

  const cardSpecs = [
    {
      semanticId: "uk_share_card",
      table: "CountrySummary",
      property: "UK Revenue Share",
      label: "英国收入占比",
      color: COLORS.orange,
      x: 32,
      width: 440,
      precision: 1,
    },
    {
      semanticId: "cross_border_card",
      table: "CountrySummary",
      property: "Cross-Border Revenue",
      label: "跨境销售额",
      color: COLORS.blue,
      x: 496,
      width: 440,
      displayUnits: 1000000,
      precision: 2,
    },
    {
      semanticId: "cancellation_rate_card",
      table: "CancellationCountry",
      property: "Cancellation Rate",
      label: "全周期取消率",
      color: COLORS.orange,
      x: 960,
      width: 440,
      precision: 1,
    },
    {
      semanticId: "broad_product_card",
      table: "ProductSummary",
      property: "Broad Demand Product",
      label: "订单覆盖最广商品编码",
      color: COLORS.blue2,
      x: 1424,
      width: 464,
      precision: 0,
    },
  ];

  cardSpecs.forEach((spec, index) => {
    visuals.push(
      cardVisual({
        pageKey,
        y: 120,
        height: 152,
        order: 4 + index,
        displayUnits: 1,
        ...spec,
      }),
    );
  });

  const countryFilters = [
    categoricalFilter({
      key: "country-cross-border",
      table: "CountrySummary",
      property: "market_scope",
      value: "cross_border",
      alias: "c",
    }),
    topNFilter({
      key: "country-top-8",
      table: "CountrySummary",
      category: "country",
      orderBy: "revenue_gbp",
      top: 8,
      alias: "c",
    }),
  ];

  const productFilters = [
    categoricalFilter({
      key: "product-merchandise",
      table: "ProductSummary",
      property: "product_type",
      value: "merchandise",
      alias: "p",
    }),
    topNFilter({
      key: "product-top-7",
      table: "ProductSummary",
      category: "description",
      orderBy: "revenue_gbp",
      top: 7,
      alias: "p",
    }),
  ];

  visuals.push(
    cartesianVisual({
      pageKey,
      semanticId: "country_ranking",
      visualType: "barChart",
      roles: {
        Category: role([
          columnProjection("CountrySummary", "country", "国家", true),
        ]),
        Y: role([
          measureProjection("CountrySummary", "Country Revenue", "销售额"),
        ]),
      },
      title: "跨境市场销售额 Top 8",
      subtitle: "仅显示英国以外市场",
      x: 32,
      y: 296,
      width: 600,
      height: 512,
      order: 8,
      sort: sortDefinition(
        measure("CountrySummary", "Country Revenue"),
        "Descending",
      ),
      seriesColors: [
        { queryRef: "CountrySummary.Country Revenue", color: COLORS.blue },
      ],
      showLegend: false,
      showLabels: true,
      filters: countryFilters,
    }),
    cartesianVisual({
      pageKey,
      semanticId: "product_ranking",
      visualType: "barChart",
      roles: {
        Category: role([
          columnProjection("ProductSummary", "description", "商品", true),
        ]),
        Y: role([
          measureProjection("ProductSummary", "Product Revenue", "销售额"),
        ]),
        Tooltips: role([
          aggregationProjection(
            "ProductSummary",
            "stock_code",
            "商品编码",
            3,
          ),
          measureProjection("ProductSummary", "Product Orders", "订单数"),
          measureProjection(
            "ProductSummary",
            "Product Active Customers",
            "活跃客户数",
          ),
        ]),
      },
      title: "商品销售额 Top 7",
      subtitle: "橙色表示仅由 1 个订单贡献的异常商品",
      x: 656,
      y: 296,
      width: 600,
      height: 512,
      order: 9,
      sort: sortDefinition(
        measure("ProductSummary", "Product Revenue"),
        "Descending",
      ),
      showLegend: false,
      showLabels: true,
      barColorRule: {
        table: "ProductSummary",
        category: "description",
        categoryValue: "PAPER CRAFT , LITTLE BIRDIE",
      },
      filters: productFilters,
    }),
    scatterVisual({
      pageKey,
      semanticId: "cancel_scatter",
      title: "市场规模与取消率",
      subtitle: "气泡越大代表销售额越高；仅显示可识别订单 ≥ 30",
      x: 1280,
      y: 296,
      width: 608,
      height: 512,
      order: 10,
      filters: [
        advancedMinimumFilter({
          key: "scatter-min-orders",
          table: "CancellationCountry",
          property: "all_identifiable_orders",
          minimum: 30,
          alias: "k",
        }),
      ],
    }),
  );

  visuals.push(
    matrixVisual({
      pageKey,
      semanticId: "market_detail",
      rows: [columnProjection("DimCountry", "country", "国家")],
      columns: [],
      values: [
        measureProjection("CountrySummary", "Country Revenue", "销售额"),
        aggregationProjection(
          "CountrySummary",
          "order_count",
          "有效订单",
          0,
        ),
        aggregationProjection(
          "CountrySummary",
          "active_customers",
          "活跃客户",
          0,
        ),
        measureProjection(
          "CancellationCountry",
          "Identifiable Orders",
          "可识别订单",
        ),
        measureProjection(
          "CancellationCountry",
          "Cancelled Orders",
          "取消订单",
        ),
        measureProjection(
          "CancellationCountry",
          "Cancellation Rate",
          "取消率",
        ),
      ],
      title: "市场证据表 · 按销售额降序",
      subtitle: null,
      x: 32,
      y: 832,
      width: 912,
      height: 216,
      order: 11,
      sort: sortDefinition(
        measure("CountrySummary", "Country Revenue"),
        "Descending",
      ),
    }),
    tableVisual({
      pageKey,
      semanticId: "product_detail",
      projections: [
        columnProjection("ProductSummary", "stock_code", "商品编码"),
        columnProjection("ProductSummary", "description", "商品"),
        columnProjection("ProductSummary", "revenue_gbp", "销售额"),
        columnProjection("ProductSummary", "order_count", "订单数"),
        columnProjection(
          "ProductSummary",
          "active_customers",
          "活跃客户",
        ),
      ],
      title: "商品证据表 · 按销售额降序",
      x: 968,
      y: 832,
      width: 920,
      height: 216,
      order: 12,
      sort: sortDefinition(
        column("ProductSummary", "revenue_gbp"),
        "Descending",
      ),
      filters: [
        categoricalFilter({
          key: "product-detail-merchandise",
          table: "ProductSummary",
          property: "product_type",
          value: "merchandise",
          alias: "d",
        }),
      ],
    }),
  );

  writeVisuals(pageKey, visuals);
  const page = basePage(pageDefinitions[2]);
  const slicerId = stableId(`${pageKey}:country_slicer`);
  page.visualInteractions = [
    "product_ranking",
    "product_detail",
    "broad_product_card",
  ].map((target) => ({
    source: slicerId,
    target: stableId(`${pageKey}:${target}`),
    type: "NoFilter",
  }));
  page.visualInteractions.push(
    {
      source: stableId(`${pageKey}:country_ranking`),
      target: stableId(`${pageKey}:cancel_scatter`),
      type: "HighlightFilter",
    },
    {
      source: stableId(`${pageKey}:cancel_scatter`),
      target: stableId(`${pageKey}:country_ranking`),
      type: "HighlightFilter",
    },
  );
  writeJson(path.join(pagesDir, PAGE_IDS[pageKey], "page.json"), page);
}

const batch = process.argv[2] ?? "all";
const validBatches = new Set(["base", "overview", "customer", "market", "all"]);
if (!validBatches.has(batch)) {
  throw new Error(
    `Unknown batch "${batch}". Use base, overview, customer, market, or all.`,
  );
}

if (batch === "base" || batch === "all") writeBase();
if (batch === "overview" || batch === "all") buildOverview();
if (batch === "customer" || batch === "all") buildCustomer();
if (batch === "market" || batch === "all") buildMarket();

console.log(`Built Power BI report batch: ${batch}`);
