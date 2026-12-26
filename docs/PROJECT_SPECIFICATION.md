# RetailPulse | Project specification, data model and QA

## Business and functional requirements

### Business case

Business scenario: a five-store retail operation relies on disconnected POS and spreadsheet reports. Operations analysts need consistent sales and inventory KPIs, while buyers need a prioritized review queue.

**Objectives:** provide reconciled daily KPIs; identify lost demand by store/category; surface SKU/store reorder and overstock exceptions; make business rules auditable. The proposed requirements are based on the modeled business scenario; stakeholder roles are defined below.

| Role | Decision |
|---|---|
| Retail manager | Review revenue, margin, store performance |
| Inventory planner | Identify reorder / overstock action and validate suggested quantities |
| Business analyst | Reconcile KPI definitions and test results |
| Systems analyst | Maintain grain, source lineage and validations |

**Scope:** a 2025 daily dataset, one snapshot at 2025-12-31, relational analytics, Power BI and Tableau reporting, human-reviewed recommendations. **Out of scope:** live ERP/POS integration, batch jobs in production, user access controls, supplier ordering, shipping/tax/returns and cloud deployment.

| ID | Requirement | Priority |
|---|---|---|
| BR-01 | Consolidate store/product/day reporting without duplicates. | Must |
| BR-02 | Report revenue, gross profit, margin, fill rate and stockout day rate consistently. | Must |
| BR-03 | Let operations investigate monthly, store and category trends. | Must |
| BR-04 | Produce 200 auditable year-end inventory decisions with MOQ-aware suggestions. | Must |
| BR-05 | Demonstrate both BI platforms from matching data and definitions. | Must |
| BR-06 | Document tests, traceability and known limitations. | Must |

| ID | Functional specification |
|---|---|
| FR-01 | Load three dimensions and sales fact using SQLite primary and foreign keys. Require a continuous 365-day date series; all 73,000 records reconcile. |
| FR-02 | Compute revenue and profit from cents, and ratios as numerator/denominator. A zero denominator returns blank (Power BI) or null (SQL/Tableau). Use weighted fill rate, not average row ratios. |
| FR-03 | Show monthly revenue, revenue by category and lost units by store. Provide business filters in Power BI; Tableau worksheets can be filtered in Desktop. |
| FR-04 | Calculate 28-day mean/standard deviation of requested units and safety stock; determine order trigger and round up to MOQ. Snapshot excludes calendar slicers. |
| FR-05 | Power BI contains a star model and 3 main pages; Tableau contains 2 dashboards and equivalent reporting data. Reconcile the full-year baseline. |
| FR-06 | Capture automated checks, manual desktop test cases and traceability. No unexecuted test marked pass. |

### User stories & acceptance criteria

- **US-01 (BR-01):** As an analyst, I want a consistent store/SKU/day grain. Given 5 stores, 40 SKUs and 365 days, when loaded, then there are exactly 73,000 unique fact rows, zero FK errors and zero inventory continuity violations.
- **US-02 (BR-02):** As a retail manager, I want consistent KPIs. Given all stores/all products/2025, the SQL rollup and BI reports reconcile to the baseline to displayed precision.
- **US-03 (BR-03):** As an operations manager, I want to find lost units by store and trends by month. Given an overview, charts represent all twelve months and distinguish sales volume from requested demand. When a Power BI store/category slicer is selected, related sales charts change together.
- **US-04 (BR-04):** As an inventory buyer, I want a year-end action list. Given the latest snapshot, all 200 pairs appear and every REORDER quantity is positive and divisible by the MOQ; HOLD/OVERSTOCK suggestions equal zero.
- **US-05 (BR-05):** As an analyst, I want the same data in both BI tools. Given each workbook/report, desktop software opens it and the displayed totals match the control file; if connection or preview issues occur, the rebuild guide provides the same fields.
- **US-06 (BR-06):** As a systems analyst, I want traceable QA evidence. Each BR maps to an FR, code/data/report and validation case; any GUI-dependent acceptance is explicitly pending.

### Non-functional considerations

Repeatable seed and dependency-free Python data pipeline; local files only; no PII; no network connector required for BI data; explicit data units and point-in-time inventory. Desktop responsiveness and user acceptance remain manual evaluation items, not measured claims.

## Process analysis and data dictionary

### AS-IS and TO-BE

```mermaid
flowchart TD
 A[Store-level POS and inventory files] --> B[Manual spreadsheet consolidation]
 B --> C[Inconsistent KPI formulas]
 C --> D[Buyer detects shortages late]
 D --> E[Reactive order]
```

```mermaid
flowchart TD
 A[Daily store/SKU data] --> B[Validated relational tables]
 B --> C[Shared KPI definitions]
 C --> D[Sales and service overview]
 B --> E[Inventory snapshot and rules]
 E --> F[Reorder and overstock queue]
 F --> G[Planner reviews supplier capacity and approves]
 G --> H[Future purchase order outside scope]
```

| Gap | Proposed control |
|---|---|
| Inconsistent totals | SQL-controlled fact grain, cents-based reconciliation, common measure definitions |
| Reactive ordering | ROP with safety stock, inventory position, MOQ; review before execution |
| Stockout demand hidden in sales | Explicit requested, sold and lost unit fields |
| Inventory double-counted over dates | Dedicated 31 Dec snapshot; no historical aggregation of inventory positions |
| Unverified changes | Requirements traceability and test evidence |

### Relational model

```mermaid
erDiagram
 DIM_DATE ||--o{ FACT_SALES : date_key
 DIM_STORE ||--o{ FACT_SALES : store_id
 DIM_PRODUCT ||--o{ FACT_SALES : sku_id
 DIM_STORE ||--o{ INVENTORY_SNAPSHOT : store_id
 DIM_PRODUCT ||--o{ INVENTORY_SNAPSHOT : sku_id
 DIM_DATE { int date_key PK }
 DIM_STORE { int store_id PK }
 DIM_PRODUCT { int sku_id PK }
 FACT_SALES { int date_key PK
 int store_id PK
 int sku_id PK }
 INVENTORY_SNAPSHOT { int store_id PK
 int sku_id PK }
```

Snapshot is supplied as CSV; unlike the relational daily sales fact it is not loaded as a SQLite table. It shares the Store and Product dimensions in Power BI.

| File | Grain / fields |
|---|---|
| dim_store.csv | store_id key, store name, grouping region |
| dim_product.csv | sku_id key, sku label, category, price_cents, cost_cents, replenishment lead_days, moq order multiple |
| dim_date.csv | date_key YYYYMMDD key, ISO date, month YYYY-MM, quarter |
| fact_sales.csv | date_key/store_id/sku_id composite key; opening_units, received_units, requested_units, sold_units, lost_units, closing_units, on_order_units; revenue_cents, gross_profit_cents; stockout_day flag |
| sales.csv | Flat Tableau view of daily fact, with labels, date/month/quarter, demand and fulfillment counts and monetary values in USD (not cents) |
| inventory.csv | date_key 20251231, store_id, sku_id, dimension labels; lead_days, moq, closing_units, on_order_units, avg_daily_demand, safety_stock, reorder_point, inventory_position, target_units, recommended_order, action |
| kpi_baseline.json | Control totals for full-year sales and latest snapshot |

### KPI glossary and inventory policy

- Revenue = SUM(revenue_cents)/100; Tableau uses SUM(revenue).
- Gross profit = SUM(gross_profit_cents)/100; excludes operating costs, tax, returns and freight.
- Gross margin = gross profit / revenue.
- Fill rate = sold units / requested units (weighted).
- Stockout-day rate = number of rows with lost demand / number of daily store-SKU rows.
- Lost units = requested units minus sold units (requested demand is modeled explicitly in the dataset).
- Closing units = opening + receipts − sold. Opening next day = previous closing.
- On-order units = not yet received. Inventory position = closing + on-order, assuming no backorders.
- Safety stock = ceil(1.645 × population SD of trailing 28 daily requested units × sqrt(lead days)). The multiplier is a 95% normal-distribution heuristic, not proof of actual service level.
- Reorder point = ceil(mean daily demand × lead days) + safety stock.
- Target = ceil(mean daily demand × (lead days + 14)) + safety stock.
- If inventory position < reorder point: REORDER with order qty ceil((target − position)/MOQ) × MOQ, floored at zero.
- If position > target + ceil(mean × 14): REVIEW OVERSTOCK, zero order units. Otherwise HOLD, zero order units.
- At equality to the reorder point, HOLD (unless overstock rule applies). Counts and units are as of Dec 31, not cumulative.

The modeled baseline includes a historical replenishment policy and five late-year bulk receipts to evaluate reorder, hold and overstock decisions. Impact from adopting the proposed policy is outside the analysis scope.

## Traceability and acceptance testing

### Automated validation (executed)

| Test | BR / FR | Evidence | Expected and observed |
|---|---|---|---|
| AT-01 | 01 / 01 | SQL schema + test_01 | 73,000 unique rows, 5 stores, 40 SKUs, 365 dates, no FK violations — PASS |
| AT-02 | 01 / 01 | test_02 | zero inventory balance and continuity violations — PASS |
| AT-03 | 02 / 02 | test_03 | flat Tableau input reconciles revenue, profit, fill rate — PASS |
| AT-04 | 02 / 02 | test_04 | SQL KPIs match control totals — PASS |
| AT-05 | 04 / 04 | test_05 | latest closing and on-order counts match, 200 unique pairs — PASS |
| AT-06 | 04 / 04 | test_06 | every action and order qty independently recomputed — PASS |
| AT-07 | 03 / 03 | test_07 | six advanced SQL statements execute — PASS |
| AT-08 | 05 / 05 | test_08 | Power BI embedded CSV payloads byte-match sources — PASS |
| AT-09 | 05 / 05 | test_09 | report field and relationship references resolve; bounds within pages — PASS |
| AT-10 | 05 / 05 | test_10 | Tableau XML/ZIP and sheet/data source refs resolve — PASS |

All 10 automated checks passed using Python unittest. Run the current checks from the repository root with `python -m unittest discover -s tests -v`. The original Power BI source also passed schema validation for 38 files. Stakeholder and desktop acceptance are separate from technical validation.

### Manual desktop UAT (pending)

| ID | BR / FR | Steps | Expected result | Status |
|---|---|---|---|---|
| UAT-01 | 05 / 05 | Open .pbip and refresh | 5 tables load; three pages; no visual error | Pending |
| UAT-02 | 02 / 02 | Power BI overview, no filters | $16,114,351.54 revenue, $6,965,964.38 gross profit, 43.23% margin, 85.77% fill | Pending |
| UAT-03 | 03 / 03 | Select one Store and Category on overview | Cards/charts restrict to selected scope; clear slicer restores baseline | Pending |
| UAT-04 | 04 / 04 | Power BI Action Queue, filter action REORDER | 68 full-scope reorder pairs; recommended total 10,368; no non-reorder rows | Pending |
| UAT-05 | 05 / 05 | Open .twbx and reconnect CSVs if asked | Two dashboards and 14 worksheets, no missing data fields | Pending |
| UAT-06 | 02 / 02 | Tableau Executive Overview with no filters | Same all-store KPI baseline (rounded per display) | Pending |
| UAT-07 | 04 / 04 | Tableau inventory dashboard | 68 reorder, 5 overstock, 127 hold, 10,368 recommended units | Pending |
| UAT-08 | 06 / 06 | Independently compare one store and one month against SQL | display agrees with filtered fact; save project and note any defects | Pending |

Record date, app versions, actual result, pass/fail, defect and screenshot after executing these cases. Do not mark as pass before execution.
