# Data Quality Report - 2025 compliance period

> **SIMULATED DATA - ESTIMATED CREDITS ONLY.** Not a regulatory submission. Regulatory parameters are real (SOR/2022-140); operational data and clients are fictional.

**Issues logged:** 892  |  **High severity:** 266  |  **Tables checked:** 6

## Issues by table and type
| table                | issue_type                        | severity   |   count |
|:---------------------|:----------------------------------|:-----------|--------:|
| biogas_production    | missing_value                     | Low        |      26 |
| biogas_production    | duplicate_record                  | Medium     |      20 |
| biogas_production    | incorrect_unit                    | Medium     |      18 |
| biogas_production    | invalid_date                      | Medium     |       8 |
| biogas_production    | missing_value                     | High       |       6 |
| biogas_production    | negative_value                    | High       |       6 |
| biogas_production    | outlier                           | High       |       6 |
| biogas_production    | conflicting_duplicate_id          | High       |       1 |
| cross_table          | shared_facility_double_count_risk | High       |       1 |
| ev_charging_sessions | duplicate_record                  | Medium     |     153 |
| ev_charging_sessions | missing_value                     | Low        |     145 |
| ev_charging_sessions | missing_value                     | High       |      61 |
| ev_charging_sessions | invalid_date                      | Medium     |      60 |
| ev_charging_sessions | negative_value                    | High       |      46 |
| ev_charging_sessions | physically_implausible            | High       |      45 |
| ev_charging_sessions | outlier                           | High       |      32 |
| ev_charging_sessions | incorrect_unit                    | High       |      30 |
| ev_charging_sessions | incorrect_unit                    | Medium     |      30 |
| ev_charging_sessions | invalid_date                      | High       |       1 |
| projects             | not_registered                    | High       |       2 |
| regulatory_reports   | documentation_gap                 | Medium     |      32 |
| regulatory_reports   | late_submission                   | Medium     |      24 |
| regulatory_reports   | missing_record                    | High       |       1 |
| rng_production       | zero_value_downtime               | Info       |      28 |
| rng_production       | calculation_discrepancy           | Medium     |      27 |
| rng_production       | duplicate_record                  | Medium     |      21 |
| rng_production       | missing_value                     | Low        |      19 |
| rng_production       | injection_exceeds_production      | High       |      10 |
| rng_production       | invalid_date                      | Medium     |       8 |
| rng_production       | missing_value                     | Medium     |       7 |
| rng_production       | missing_value                     | High       |       6 |
| rng_production       | negative_value                    | High       |       6 |
| rng_production       | outlier                           | High       |       6 |

## Actions taken (top 15)
| action_taken                                                      |   count |
|:------------------------------------------------------------------|--------:|
| Removed exact duplicate row                                       |     194 |
| Imputed project-month median (analytics only)                     |     112 |
| Recomputed from timestamps                                        |      78 |
| Recovered from record sequence / timestamps                       |      76 |
| Quarantined - credit quantity missing, not imputed                |      73 |
| Quarantined - exceeds charger capability                          |      45 |
| Set to null; imputed                                              |      35 |
| Quarantined - robust z > 8; investigate with client               |      32 |
| Implied power > charger rating; value is Wh labelled kWh -> /1000 |      30 |
| Converted Wh -> kWh                                               |      30 |
| Kept - zero output (downtime); no credits                         |      28 |
| Recalculated as rng_produced_m3 x 38 MJ/m3                        |      27 |
| Set to null; record quarantined                                   |      23 |
| Converted ft3 -> m3 (/35.3147)                                    |      18 |
| Missing meter calibration cert                                    |      13 |

## Detection test - recall against the injected-defect ledger
The generator records every defect it injects (`data/raw/_injected_defects.csv`).
The validator never reads that file; it is only used afterwards to score detection.

| defect_type                  |   injected |   detected |   recall_pct |
|:-----------------------------|-----------:|-----------:|-------------:|
| calculation_discrepancy      |         25 |         25 |          100 |
| duplicate_record             |        195 |        195 |          100 |
| incorrect_unit               |         78 |         78 |          100 |
| injection_exceeds_production |         10 |         10 |          100 |
| invalid_date                 |         77 |         77 |          100 |
| missing_value                |        236 |        236 |          100 |
| negative_value               |         58 |         58 |          100 |
| outlier                      |         57 |         57 |          100 |

Caveat: 100% recall is on defects this project designed. Real client data will contain
defect types not anticipated here, so the issue log is a starting point for investigation,
not proof of clean data.

## Rules applied
| Check | Rule | Action |
|---|---|---|
| Duplicates | Exact row duplicates; same ID with different content | Drop / flag High |
| Dates | Strict ISO parse; must fall in 2025 | Recover from sequence or timestamps, else quarantine |
| Units | `ft3` -> m3 (/35.3147); `Wh` -> kWh (/1000); implied power > 20x charger rating = Wh mislabelled | Convert + log |
| Physics | Implied charging power > 1.1x rated kW | Quarantine |
| Negatives | Any negative quantity | Null; quarantine if credit quantity |
| Outliers | Robust z (median/MAD) > 6 per project (8 per EV station), high side | Quarantine pending client confirmation |
| Missing | Credit quantities never imputed; other fields project-month median | Quarantine / impute + flag |
| Energy check | RNG energy = m3 x 38 MJ/m3 (Schedule 2) within 2% | Recalculate |
| Double counting | Biogas sent to upgrader excluded from s.95 biogas credits (s.95(2)); RNG vehicle volume removed from pipeline volume; injection <= production | Exclude / cap |
| Registration | Unregistered projects | Credits shown as "Potential" only |
| Reporting | s.121 quarterly deadlines; documentation completeness | Flag late / gaps |
