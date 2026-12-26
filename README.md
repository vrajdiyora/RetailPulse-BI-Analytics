# RetailPulse | Retail Sales & Inventory Decision Support

**SQL • Power BI • Tableau • Business analysis**

RetailPulse is a retail analytics and decision-support project that consolidates sales, profitability, demand fulfillment and inventory performance. It provides consistent business KPIs, interactive reporting and a rule-based replenishment queue to support inventory planning.

## At a glance

| Scope | Evidence |
|---|---:|
| Daily store-SKU records | 73,000 |
| Time period | Jan 1–Dec 31, 2025 |
| Stores / products | 5 / 40 |
| Inventory snapshot pairs | 200 |
| Power BI source | 3 pages, 5 tables, 5 relationships, 16 DAX measures |
| Tableau source | 2 dashboards, 14 worksheets |
| Automated checks | 10 passed |

**Data source:** A reproducible synthetic retail dataset, constructed with a fixed random seed for consistent analysis.

## Business outcomes to explore

- Which categories and stores drive revenue and margin?
- Where are demand and fulfillment diverging?
- Which store/SKU pairs need a replenishment review?
- Do BI totals reconcile to the relational source?

### 2025 KPI baseline

| KPI | Value |
|---|---:|
| Sales revenue | $16,114,351.54 |
| Gross profit | $6,965,964.38 |
| Gross margin | 43.23% |
| Units sold | 537,056 |
| Requested units | 626,186 |
| Demand fill rate | 85.77% |
| Stockout-day rate | 15.81% |
| Year-end reorder / hold / overstock review | 68 / 127 / 5 |
| Suggested order quantity | 10,368 units |

## Dashboard previews

Analytical previews calculated from the project dataset. Editable Power BI and Tableau sources are included.

![Executive analytics preview](previews/executive_preview.png)

![Inventory analysis preview](previews/inventory_preview.png)

## How to open the project

### Power BI Desktop (Windows)

1. Extract the ZIP, preserving all directories.
2. Install or update [Power BI Desktop](https://powerbi.microsoft.com/desktop/).
3. In Desktop, enable project and enhanced report format preview features if your release still requires them (File → Options and settings → Options → Preview features), then restart.
4. Open `powerbi/RetailPulse.pbip`. Keep the associated .Report and .SemanticModel directories together. The Power Query import partitions embed the bundled CSV content, so no absolute file path is required.
5. Refresh the model, review three pages, and optionally import `powerbi/RetailPulse.theme.json` using View → Themes → Browse for themes. Check totals against `data/kpi_baseline.json`.
6. Save a local .pbix from Desktop if you need the binary file. The repository includes editable .pbip source. If a Desktop release reports incompatibility, follow [the exact rebuild guide](docs/DASHBOARD_BUILD_GUIDE.md) using the provided CSVs and DAX.

Microsoft documents PBIP as a source-control-friendly format: [Power BI projects](https://learn.microsoft.com/power-bi/developer/projects/projects-overview) and [enhanced report format](https://learn.microsoft.com/power-bi/developer/embedded/projects-enhanced-report-format).

### Tableau Desktop / Tableau Public desktop app

1. Open `tableau/RetailPulse.twbx` (the packaged workbook includes both sources).
2. If Tableau asks to locate files, open `tableau/RetailPulse.twb` and re-point Daily Sales and Inventory Snapshot to `tableau/Data/sales.csv` and `tableau/Data/inventory.csv`.
3. Review Executive Overview and Inventory Action Queue, verify the KPI baseline, and save the workbook from your installed Tableau version.
4. To publish to Tableau Public, sign in and publish through the app. For custom calculations and fallback construction, see [Dashboard Build Guide](docs/DASHBOARD_BUILD_GUIDE.md).

See [Tableau packaged workbooks](https://help.tableau.com/current/pro/desktop/en-us/save_savework_packagedworkbooks.htm).

### SQL and data validation (optional; Python standard library only)

From the project root using Python 3.10+:

```bash
python scripts/build_sqlite.py
python -m unittest discover -s tests -v
```

Open `data/retailpulse.db` in a SQLite client such as DB Browser for SQLite and run `sql/analytics.sql`. The bundled database is disposable and can be regenerated.

For complete reproducibility, regenerate the CSVs and both source artifacts:

```bash
python scripts/build_data.py
python scripts/build_sqlite.py
python scripts/build_powerbi.py
python scripts/build_tableau.py
python -m unittest discover -s tests -v
```

Run the documentation previews optionally with matplotlib installed: `python scripts/build_previews.py`.

## Architecture

```mermaid
flowchart LR
 A[Retail data generation] --> B[CSV dimensions and fact]
 B --> C[SQLite relational database]
 C --> D[SQL analytics / reconciliation]
 B --> E[Power BI star model and DAX]
 B --> F[Flattened Tableau reporting source]
 A --> G[Year-end inventory policy]
 G --> E
 G --> F
 D --> H[Automated QA]
 E --> I[BI desktop acceptance]
 F --> I
```

The sales fact is one row per date × store × SKU. The inventory recommendation table is a single as-of-date snapshot, filtered by store and product only; it is deliberately not joined to the historical calendar. Inventory position = closing units + pending units. A heuristic safety-stock/lead-time policy generates review recommendations, not automatic purchase orders.

## Technical documentation

- [Project specification, data model and QA](docs/PROJECT_SPECIFICATION.md)
- [Dashboard build guide](docs/DASHBOARD_BUILD_GUIDE.md)

## Quality assurance

All 10 automated checks passed, including SQL reconciliation, inventory rules, embedded data consistency and report references. The original Power BI source passed schema validation for 38 files. Native Power BI and Tableau desktop acceptance testing remains pending; follow the [acceptance test plan](docs/PROJECT_SPECIFICATION.md#traceability-and-acceptance-testing) to verify opening, refresh, filters and visual layout.

## Scope and assumptions

The synthetic dataset uses fixed lead times, excludes returns, taxes and freight, and assumes known requested demand. Recommendations are calculated for review by an inventory planner; supplier orders and production integration are outside scope. The KPI baseline describes the modeled business scenario, not measured implementation outcomes.
