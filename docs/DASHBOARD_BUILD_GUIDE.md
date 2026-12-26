# BI Dashboard build and desktop validation

The editable Power BI project includes three pages, and the Tableau workbook includes two dashboards. Structural validation is complete; desktop opening, refresh and interactions remain to be verified. The steps below provide a consistent rebuild and customization workflow using the supplied data and measures.

## Power BI manual fallback / customization

1. In Power BI Desktop Get Data → Text/CSV import `dim_store.csv`, `dim_product.csv`, `dim_date.csv`, `fact_sales.csv`, `inventory.csv` from data/. Rename to Store, Product, Calendar, Sales, Inventory.
2. Set IDs and numeric counts/cents as Whole Number, date as Date, avg_daily_demand as Decimal, month/quarter and labels as Text. Set keys to Don't summarize.
3. In Model view create single-direction one-to-many relationships: Store[store_id] → Sales and Inventory[store_id]; Product[sku_id] → Sales and Inventory[sku_id]; Calendar[date_key] → Sales[date_key]. Do not connect Calendar to Inventory.
4. Create the measures in `powerbi/DAX_MEASURES.md` in their indicated tables. Use currency for Revenue/Gross Profit, percent for rates, whole-number counts.
5. Create the following report pages using 1280×720 canvas. Import optional RetailPulse.theme.json. Use cards across the top, three slicers below, charts under them. Add visual titles as shown. Set chart month ascending.
6. Verify data totals; save as .pbix or .pbip. Replace/extend the source with your validated Desktop result.

| Page | Cards | Filters | Main visuals |
|---|---|---|---|
| Executive Overview | Revenue, Gross Profit, Gross Margin %, Fill Rate %, Units Sold | Store, Category, Quarter | Line: Calendar month vs Revenue; horizontal bar: Product category vs Revenue |
| Service Performance | Fill Rate %, Lost Units, Stockout Day Rate, Stockout Days, Requested Units | Store, Category, Quarter | Line: month vs Fill Rate %; bar: Store vs Lost Units |
| Inventory Action Queue | SKU Store Pairs, Reorder Pairs, Overstock Pairs, Recommended Units, Closing Units | Store, Category, action | Bar: Inventory action vs SKU Store Pairs; table: Store, Product sku, action, inventory_position, reorder_point, Recommended Units |

## Tableau manual fallback / customization

1. Create a new Tableau workbook. Connect → Text File → data/sales.csv. Rename the data source Daily Sales; check date is Date and month is a discrete string. Set revenue/gross_profit to Number (decimal). Open a second connection to data/inventory.csv and rename it Inventory Snapshot. Do not join the sources; they have different grains.
2. Create calculated fields from `tableau/CALCULATED_FIELDS.md`. Use percentage formats for ratios and currency for revenue/profit. Create the Pair Count calc with formula 1 and aggregate SUM.
3. Create worksheets using the shelves below. Use store labels as categorical dimensions rather than geographic coordinates. For KPI sheets set Marks to Text and drag the measure to Text without dimensions. For month charts drag discrete month to Columns and aggregate measure to Rows. Sort month ascending.
4. Create fixed-size 1280×800 dashboards. Add sheets as tiled or floating containers. Place cards first, trends and bar charts beneath. For analysis, use worksheet filters and optionally apply them to all worksheets using the same data source. For the order queue add action filter and select REORDER.
5. On each dashboard check control totals. Save as packaged workbook (.twbx). Optionally publish using Tableau Public.

| Sheet | Source | Rows | Columns / marks |
|---|---|---|---|
| Revenue | Daily Sales | — | SUM(revenue), Text |
| Gross Profit | Daily Sales | — | SUM(gross_profit), Text |
| Fill Rate | Daily Sales | — | fill_rate, Text |
| Gross Margin | Daily Sales | — | gross_margin, Text |
| Monthly Revenue | Daily Sales | SUM(revenue) | month, Line |
| Revenue by Category | Daily Sales | category | SUM(revenue), Bar |
| Monthly Service Level | Daily Sales | fill_rate | month, Line |
| Lost Units by Store | Daily Sales | store | SUM(lost_units), Bar |
| Reorder Pairs | Inventory Snapshot | — | SUM(reorder_flag), Text |
| Overstock Pairs | Inventory Snapshot | — | SUM(overstock_flag), Text |
| Recommended Units | Inventory Snapshot | — | SUM(recommended_order), Text |
| Action Distribution | Inventory Snapshot | action | SUM(pair_count), Bar |
| Order Queue by Store | Inventory Snapshot | store, sku | SUM(recommended_order), Bar; color action |
| Recommended Units by Category | Inventory Snapshot | category | SUM(recommended_order), Bar |

Create Executive Overview with the first eight sheets and Inventory Action Queue with the last six. On the second dashboard the store/SKU queue may need scroll or a filter. Add a filter for action REORDER when reviewing orders.

## Common validation

Compare with data/kpi_baseline.json for the full population. Ratios are weighted. In Tableau, do not use AVG(sold/requested). In Power BI, do not connect inventory snapshot to historical dates. Save screenshots only after native GUI verification.
