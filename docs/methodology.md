# Methodology

> Simulated data, estimated credits. The formulas and parameters follow the Clean Fuel
> Regulations (SOR/2022-140). The volumes, clients and project CIs are invented.

## 1. CFR in one paragraph
The CFR requires primary suppliers of gasoline and diesel to cut the lifecycle carbon
intensity (CI) of their fuel. The cut starts at 3.5 gCO2e/MJ in 2023 and grows each year to
14 gCO2e/MJ in 2030. Suppliers comply partly by buying **compliance credits** (1 credit = 1 t CO2e).
Other parties create those credits in three categories:
- **CC1:** projects that lower the CI of fossil fuels
- **CC2:** supplying low-CI fuels
- **CC3:** supplying fuel or energy to advanced vehicles, such as EV charging

This project models the CC2 gaseous-class pathways (biogas, RNG) and the CC3 pathways
(EV charging, RNG supplied to vehicles).

## 2. Common structure
Every pathway uses the same form:

```
credits (t CO2e) = CIdiff (gCO2e/MJ) x Energy (MJ) x 10^-6
```

What changes between pathways is the **reference CI**, the **fuel CI**, the **EER** and the
**energy basis**:

| Pathway code | Section | CIdiff | Energy basis |
|---|---|---|---|
| BIOGAS_S95 | s.95(4) gaseous class | 67.8 - CI_biogas | creditable m3 x 18.57 MJ/m3 |
| BIOGAS_S96 | s.96(3) biogas to electricity | MIN(grid CI, 96) - CI_elec, where CI_elec = CI_biogas x Q x D / E (s.96(2)) | electricity produced (MJ) |
| RNG_S95 | s.95(4) gaseous class | 67.8 - CI_rng | pipeline m3 not sent to vehicles x 38 MJ/m3 |
| RNG_S99 | s.99(3) RNG to vehicles | (CIref_liquid(year) - CI_rng) + (CI_NG - 67.8) | vehicle m3 x 38 MJ/m3 |
| EV_S101 / EV_S102 | s.101(2) / s.102(2) | EER x CIref_liquid(year) - CI_grid(province) | kWh x 3.6 MJ/kWh |

Two more rules apply to every pathway:
- A negative CIdiff produces zero credits, never negative credits.
- Credits are estimated at record level (one day, or one session) and then aggregated.

## 3. Pipeline
```
generate_data.py  ->  data/raw/            (20,109 records + injected-defect ledger)
clean_validate.py ->  data/cleaned/        (+ issue log, recall score, facility reconciliation)
calculate_credits.py -> credit fact, reconciliation, 2026 forecast, report CSVs, Power BI star schema
build_dq_report.py   -> Markdown reports
build_excel.py       -> formula-driven Excel calculator (independent re-implementation)
sql/02_analysis_queries.sql -> SQL re-implementation of EV / biogas / RNG credits
```
Credits are calculated **three independent ways**: Python engine, Excel formulas and SQL.
Each pair is cross-checked:
- Excel vs Python: all 264 calc rows PASS within 0.5%.
- SQL vs Python: all EV projects match within 0.01 t; biogas and RNG match to 3 decimals.

## 4. Data-quality policy
1. Every change is logged, with original and corrected values (`data_quality_issue_log.csv`).
2. **Credit quantities are never imputed.** Quarantined records earn zero credits until the
   client confirms them. This is the conservative choice, because verifiers reject unsupported volumes.
3. Fields that are not credit quantities (methane %, revenue, cost) may be imputed with the
   project-month median and flagged.
4. Dates are recovered where the evidence supports it:
   - In daily series, from the neighbouring record IDs.
   - In EV sessions, as start = end - duration.
   Anything else is quarantined.
5. Units are checked against physics. A kWh value that implies more than 20x the charger rating
   is a Wh value mislabelled as kWh, and is divided by 1000. A value between 1.1x and 20x the
   rating is quarantined as implausible.
6. Outliers are detected with a robust z-score: (x - median) / MAD per project, threshold 6
   (8 per EV station), high side only. Zero-output days are downtime, not outliers.

## 5. Double-counting controls
- **s.95(2):** biogas that is upgraded into RNG cannot also earn biogas credits. P03 sends about
  45% of its biogas to P09's upgrader at the shared facility FAC-QC-03, and that volume is excluded.
  The daily volumes reconcile with 0.0% mismatch.
- **RNG split:** volume credited to vehicles under s.99(3) is subtracted from the pipeline
  volume credited under s.95. The same m3 never earns credits twice.
- Pipeline injection is capped at metered production, and vehicle dispensing is capped at injection.
- Duplicate records and duplicate session IDs are removed before any calculation.

## 6. Reconciliation with client estimates
The client's quarterly estimate is compared with our calculation in five steps:
1. **Quarantine adjustment.** Our figure excludes quarantined records and the client's does not.
   So we also compute an adjusted figure that adds back each quarantined record at the
   project-quarter average.
2. **Materiality threshold.** A variance is material if it exceeds 1% **and** exceeds 0.5 t.
3. **Root-cause diagnosis.** For each material variance, the engine re-runs known error patterns
   and looks for one whose ratio matches the observed ratio within 1%. The patterns are:
   - prior-year reference CI
   - EER 3.4 used without an election
   - liquid reference applied to pipeline RNG
   - upgrader biogas double-counted
   - s.96(4) cap ignored
   - Wh/kWh confusion
4. **Result.** It found 5 material exceptions. Four were diagnosed automatically. One, a
   transposition error, is "unexplained - request workpapers", which is the right outcome.
5. **Known limit.** One injected error (P13 Q2, prior-year CIref) moves credits by 0.7 t (1.6%).
   It sits inside the quarantine-adjusted tolerance and is not flagged. Errors smaller than the
   materiality floor need a rule-based check, such as confirming the CIref year on every
   submission, not a variance test.

## 7. Forecast (2026)
2026 volume = 2025 monthly volume x (1 + growth). The growth rates are ASSUMPTIONS:
- Biogas: 0%
- RNG: +3%
- EV: +15%

EV and RNG-to-vehicle credits are recalculated with the 2026 liquid reference of 85.3, so credits
per kWh fall about 1.6% at an unchanged grid CI. Gaseous-class credits use the flat 67.8 reference.

Revenue is credits x price for four scenarios built from published ECCC averages:

| Scenario | Price (CAD/credit) | Source |
|---|---|---|
| Low | 133.00 | 2022-23 average |
| Base | 142.19 | Q2 2025 average |
| High | 157.07 | 2024 average |
| Ceiling | 350 | compliance-fund price |

## 8. Findings worth discussing
1. **The EER election decides whether EV charging creates credits in high-CI grids.** With the
   statutory EER of 2.5, CIref x EER = 216.5 g/MJ. That is below the grid CI in Alberta (218),
   Nova Scotia (224) and Saskatchewan (237), so P16, P18 and P20 earn zero. Electing the
   Specifications EER changes this; the scenario adds about 624 t.
2. **s.96 biogas-to-power only works in carbon-heavy grids**, and even there the provincial CI is
   capped at 96. In BC, QC, MB and ON the biogas electricity has a higher CI than the grid.
3. **RNG dominates credit volume** (about 87% of credits). Pipeline RNG is credited against the
   gaseous reference (67.8). Vehicle RNG is credited against the higher liquid reference (86.6),
   so the same RNG cubic metre earns about 63% more as vehicle fuel when CI_rng = 38.
