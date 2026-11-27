# Power BI build guide

The `.pbix` file is built in **Power BI Desktop (Windows)** from the CSVs in `data/powerbi/`.
It takes about 45-60 minutes the first time. The PNGs in `powerbi/mockups/` show the intended
layout of each page.

## 1. Load the data
`Home > Get data > Text/CSV` - load every file in `data/powerbi/`:

| Table | Grain | Role |
|---|---|---|
| `dim_client` | client | dimension |
| `dim_project` | project | dimension (includes client_name) |
| `dim_station` | EV station | dimension |
| `dim_date` | day, 2025-2026 | date dimension - **Mark as date table** on `date` |
| `dim_province` | province | dimension (grid CI) |
| `dim_price_scenario` | scenario | **disconnected** slicer table |
| `fact_credits` | source record (day or session) | main fact - estimated credits |
| `fact_biogas_daily` | project-day | operations |
| `fact_rng_daily` | project-day | operations |
| `fact_ev_sessions` | session | operations |
| `fact_regulatory_reports` | project-quarter | compliance + reconciliation |
| `fact_forecast_2026` | project-pathway-month | forecast |
| `fact_dq_issues` | issue | data quality |

In Power Query set types: dates as **Date**, `credit_eligible` as **True/False**, numbers as **Decimal**.
Use locale *English (Canada)* if dates mis-parse.

## 2. Relationships (Model view) - single direction, many-to-one
```
dim_client[client_id]     1 --- * dim_project[client_id]
dim_project[project_id]   1 --- * fact_credits[project_id]
dim_project[project_id]   1 --- * fact_biogas_daily[project_id]
dim_project[project_id]   1 --- * fact_rng_daily[project_id]
dim_project[project_id]   1 --- * fact_ev_sessions[project_id]
dim_project[project_id]   1 --- * fact_regulatory_reports[project_id]
dim_project[project_id]   1 --- * fact_forecast_2026[project_id]
dim_project[project_id]   1 --- * dim_station[project_id]      (or station -> sessions)
dim_station[station_id]   1 --- * fact_ev_sessions[station_id]
dim_province[province]    1 --- * dim_project[province]
dim_date[date]            1 --- * fact_credits[date]
dim_date[date]            1 --- * fact_biogas_daily[date]
dim_date[date]            1 --- * fact_rng_daily[date]
dim_date[date]            1 --- * fact_ev_sessions[date]
dim_date[date]            1 --- * fact_forecast_2026[date]
```
`dim_price_scenario` and `fact_dq_issues` stay unrelated (slicer / log table).
Keep only one active path between project and EV sessions (via station) to avoid ambiguity.

## 3. Measures
Create a table `_Measures` and paste the measures from `DAX_measures.dax`.
Format: credits `#,##0`, CAD `$#,##0`, percentages `0.0%`.

## 4. Theme
`View > Themes > Browse` -> `powerbi/cfr_theme.json` (Biogas blue, RNG orange, EV aqua -
colours follow the project type on every page).

## 5. Pages
Every page: slicers in one row at the top - **Month (dim_date)**, **Project type**, **Province**,
**Client**, and on pages 1 and 3 **Price scenario**. Add a card with `[Page Subtitle]`.

### Page 1 - Executive Overview
- Cards: `Clients`, `Projects`, `Creatable Credits (t)`, `Potential Credits (t)`, `Potential Revenue (CAD)`
- Line: `Credits (t)` by `dim_date[year_month]`, legend `dim_project[project_type]`
- Bar: `Credits (t)` by `dim_province[province]` (tooltip: grid CI)
- Stacked bar: `Credits (t)` by `dim_client[client_name]` x project type
- Table: project, pathway, registration_status, `Credits (t)`, `Potential Revenue (CAD)`

### Page 2 - Clean Energy Analytics
- Cards: `Biogas Produced (m3)`, `RNG Produced (m3)`, `Avg RNG Purity %`, `EV Sessions`, `EV Energy (MWh)`, `Methane Leakage %`
- Line: biogas m3 by week; column: RNG m3 by project with purity in tooltip
- Column: EV MWh by month; bar: `EV kWh per Session` by vehicle_type
- Map (optional): `dim_station` latitude/longitude, size = EV Energy
- Scatter: `RNG Cost per GJ` vs `Credits per TJ` by project

### Page 3 - Carbon Credit Analytics
- Cards: `Credits YTD (t)`, `Forecast Credits 2026 (t)`, `Forecast Revenue 2026 (CAD)`, `EER Election Uplift (t)`
- Bar: `Weighted CI (gCO2e/MJ)` by project, constant lines at 67.8 and 216.5
- Clustered column: `Revenue Low/Selected/High/Ceiling`
- Line: `Credits (t)` (2025) and `Forecast Credits 2026 (t)` by month
- Matrix: project x quarter, `Credits (t)` with `Credits MoM %`
- What-if (optional): `Modeling > New parameter` "EER" 2.5-5.0 to replace the scenario column

### Page 4 - Data Quality & Compliance
- Cards: `DQ Issues`, `DQ High Severity`, `Records Quarantined`, `Reconciliation Exceptions`, `Missing Reports`, `Late Submissions`
- Bar: `DQ Issues` by issue_type; donut alternative not recommended - use bar
- Column: projects by verification_status
- Table: `fact_regulatory_reports` filtered to status <> "Within tolerance": project, period,
  client estimate, calculated, variance %, suspected_root_cause - conditional format on `Exception Flag`
- Table: deadlines (submission_deadline, submitted_date, days_late, supporting_documentation)

## 6. Checks before publishing
- `Creatable Credits (t)` on page 1 = Annual_Report total for registered projects in the Excel workbook.
- `Reconciliation Exceptions` = 5, `Missing Reports` = 1 (current data).
- Every page shows the SIMULATED label.
