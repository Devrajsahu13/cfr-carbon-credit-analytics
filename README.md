# Canadian Clean Fuel Regulations - Carbon Credit Analytics

An end-to-end analytics project that estimates **Clean Fuel Regulations (CFR) compliance credits** for
biogas, renewable natural gas (RNG) and EV charging projects. It covers data validation, credit
calculation, reconciliation, forecasting and reporting, built with Python, MySQL, Excel and Power BI.

> **SIMULATED DATA - ESTIMATED CREDITS ONLY.**
> - The regulatory parameters are real, taken from SOR/2022-140 and ECCC market reports, and are
>   cited throughout.
> - Clients, projects and operational records are fictional.
> - Nothing here is a regulatory submission or a representation of any company's proprietary
>   platform. The project demonstrates transferable skills.

## Dashboard pages (preview mockups)

| Executive Overview | Clean Energy Analytics |
|---|---|
| ![Executive Overview](powerbi/mockups/page1_executive_overview.png) | ![Clean Energy Analytics](powerbi/mockups/page2_clean_energy_analytics.png) |
| **Carbon Credit Analytics** | **Data Quality & Compliance** |
| ![Carbon Credit Analytics](powerbi/mockups/page3_carbon_credit_analytics.png) | ![Data Quality & Compliance](powerbi/mockups/page4_data_quality_compliance.png) |

## Results at a glance (2025 compliance period, simulated)

**Portfolio**

| Metric | Value |
|---|---|
| Clients / projects | 10 / 20 (6 biogas, 6 RNG, 8 EV) across 8 provinces |
| Records processed | 20,109 raw records, 737 injected defects |
| Estimated credits, registered projects | **61,702 t CO2e** (+748 t potential, pending registration) |
| Value range | **$8.2M - $9.7M** at ECCC average prices ($133 - $157.07); $21.6M at the $350 ceiling |
| 2026 forecast | 63,791 t; $9.07M at the $142.19 base price |

**Data quality and validation**

| Metric | Value |
|---|---|
| Data-quality issues logged | 892 |
| Defect detection | 100% of the injected defects detected, with 0 false positives (excluding Info-level downtime logs) |
| Client estimate exceptions | 5 material errors found; 4 root causes diagnosed automatically; 1 missing report |
| Cross-checks | Python = Excel = SQL on every pathway; 25/25 pytest tests pass |

## What's inside
```
data/
  raw/          generated datasets with injected defects + _injected_defects.csv (ground truth)
  cleaned/      validated data, credit_calculations.csv, forecast_2026.csv
  reference/    CFR Schedule 1/6 values, provincial grid CI, price scenarios (real values)
  powerbi/      star schema (5 dimensions, 8 facts) ready for Power BI
src/
  cfr_params.py        every regulatory constant, with its source
  credit_engine.py     s.95, s.96, s.99(3), s.101, s.102 credit methods
  generate_data.py     synthetic data + defect injection
  clean_validate.py    validation, unit fixes, date recovery, quarantine, double-count checks
  calculate_credits.py credits, client reconciliation + root-cause diagnosis, forecast, exports
  build_excel.py       builds the formula-driven Excel calculator
  build_dq_report.py   Markdown reports
  build_dashboard_previews.py  PNG previews of the 4 dashboard pages
  run_pipeline.py      one command for the whole pipeline
sql/
  01_schema.sql        12-table relational schema with FKs, indexes and comments
  load_mysql.py        loader
  02_analysis_queries.sql  20 queries + 2 views: joins, CTEs, window functions, subqueries,
                           anti-joins, SQL re-implementation of the credit formulas
  sample_query_output.txt  results from MariaDB 10.11
excel/
  CFR_Credit_Calculator.xlsx  16 sheets, about 4,570 live formulas, 0 errors
  power_query/*.m             Power Query (M) scripts
powerbi/
  DAX_measures.dax     about 50 measures (time intelligence, scenarios, DQ, CI)
  BUILD_GUIDE.md       model, relationships and page-by-page build steps
  cfr_theme.json, mockups/*.png
reports/
  quarterly/   s.121 quarterly credit-creation templates (Q1-Q4, CSV + MD)
  annual/      s.120 annual summary, client reconciliation
  data_quality/  issue log, summary, detection recall, facility reconciliation, report
tests/         25 pytest tests: hand-worked regulatory cases + pipeline integrity
docs/          methodology, regulatory references, assumptions log, test cases,
               data dictionary, Excel guide, AI usage log
```

## Run it
```bash
pip install -r requirements.txt
python src/run_pipeline.py        # generate -> clean -> calculate -> reports (about 10 s)
pytest -q                         # 25 passed
python src/build_excel.py         # rebuild the Excel calculator
python src/build_dashboard_previews.py
mysql -u root -p < sql/01_schema.sql
python sql/load_mysql.py --user root --password <pw>
mysql -u root -p --table < sql/02_analysis_queries.sql
```
For Power BI, follow `powerbi/BUILD_GUIDE.md`. It loads `data/powerbi/*.csv` into Power BI
Desktop and adds the DAX in `powerbi/DAX_measures.dax`.

## Credit methods (SOR/2022-140)

| Pathway | Formula (t CO2e) |
|---|---|
| Biogas, gaseous class (s.95) | (67.8 - CI_biogas) x m3 x 18.57 x 10^-6 |
| Biogas to electricity (s.96) | (MIN(grid CI, 96) - CI_biogas x Q x D / E) x E x 10^-6 |
| RNG to pipeline (s.95) | (67.8 - CI_rng) x m3 x 38 x 10^-6 |
| RNG to vehicles (s.99(3)) | ((CIref_liquid - CI_rng) + (CI_NG - 67.8)) x m3 x 38 x 10^-6 |
| EV charging (s.101 / s.102) | (EER x CIref_liquid - CI_grid) x kWh x 3.6 x 10^-6 |

The 2025 liquid reference CI is 86.6. Provincial grid CIs come from Schedule 6 s.9. The default
EER is the statutory 2.5. Details are in `docs/methodology.md`.

## Findings
1. **The EER election decides EV economics in carbon-heavy grids.** At EER 2.5, 2.5 x 86.6 = 216.5 g/MJ.
   That is below the grid CI in Alberta (218), Nova Scotia (224) and Saskatchewan (237), so charging
   there creates **zero** credits unless the Specifications EER is elected and documented.
2. **s.96 biogas-to-power only pays where the grid is dirty**, and the provincial CI is capped at
   96 g/MJ. It works in AB, SK and NS, and does not in BC, QC, MB or ON.
3. **Double counting is a real risk at shared facilities.** One client counted biogas that its own
   upgrader turned into RNG, which s.95(2) prohibits. The client overstated credits by 84% for that quarter.
4. **Errors below the materiality threshold slip through variance tests.** A prior-year reference-CI
   error moved credits by 0.7 t and was not flagged. Rule-based checks, such as confirming the CIref
   year, are needed alongside variance tests.

## Mapping to the Junior Analyst responsibilities

| Responsibility | Where it is demonstrated |
|---|---|
| Data analysis & management | `clean_validate.py`, issue log, MySQL schema, Excel calculator, Power Query |
| Platform workflow support (testing, validating calculations, documenting) | Three-way Python/Excel/SQL calculation tests, pytest suite, `calculation_test_cases.md` |
| CFR credit generation, forecasts, reporting | `credit_engine.py`, s.120/s.121 report templates, 2026 forecast, reconciliation |
| AI & automation | One-command pipeline, automated root-cause diagnosis, `ai_usage_log.md` (what AI got wrong and how it was caught) |
| Project & client support | Client-level summaries, exception lists with suspected causes, documentation-gap and deadline tracking |

## Limitations
- Project carbon intensities and the Specifications EER values are assumptions. See `docs/assumptions_log.md`.
- The `.pbix` must be assembled in Power BI Desktop. The repo ships the model, the DAX, the theme and
  layout previews.
- PivotTables and Power Query connections must be added in Excel. The workbook ships pivot-ready
  tables and M scripts.
