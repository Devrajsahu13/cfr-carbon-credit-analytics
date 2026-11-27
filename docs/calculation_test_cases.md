# Calculation test cases

Automated in `tests/test_credit_engine.py` (13 unit tests) and `tests/test_pipeline_outputs.py`
(9 integration tests), plus 3 regulatory-constant tests.
Run with `pytest -q`. The current result is 25 passed.

## Unit cases (worked by hand)

| ID | Pathway | Inputs | Working | Expected (t) |
|---|---|---|---|---|
| TC-01 | EV ON 2025 | 1,000 kWh | (2.5x86.6 - 14) = 202.5 ; x 3,600 MJ x 1e-6 | **0.7290** |
| TC-02 | EV AB 2025 | 1,000 kWh | 216.5 - 218 = -1.5 -> floor 0 | **0** |
| TC-03 | EV AB, EER 3.4 | 1,000 kWh | 294.44 - 218 = 76.44 ; x 0.0036 | **0.2752** |
| TC-04 | EV ON 2026 | 1,000 kWh | (2.5x85.3 - 14) = 199.25 ; x 0.0036 | **0.7173** |
| TC-05 | Biogas s.95 | 10,000 m3, CI 22 | (67.8-22)=45.8 ; x 185,700 MJ x 1e-6 | **8.5051** |
| TC-06 | Biogas s.96 AB | Q 10,000 m3, CI 18, E 60,000 MJ | CI_elec = 18x185,700/60,000 = 55.71 ; (96-55.71) x 60,000 x 1e-6 | **2.4174** |
| TC-07 | Biogas s.96 BC | same | 11 - 55.71 < 0 | **0** |
| TC-08 | s.95(3) test | E 60,000, H 80,000, Q x D 185,700 | 140,000 / 185,700 | **0.7539 > 0.7** |
| TC-09 | RNG s.95 | 10,000 m3, CI 38 | 29.8 x 380,000 MJ x 1e-6 | **11.324** |
| TC-10 | RNG s.99(3) 2025 | 10,000 m3, CI 10 | (86.6-10) + (67.8-67.8) = 76.6 ; x 0.38 | **29.108** |
| TC-11 | Zero quantity | 0 | - | **0** |
| TC-12 | CI above reference | RNG CI 80 | 67.8-80 < 0 | **0** |
| TC-13 | Unit sensitivity | 1,000,000 vs 1,000 | linear | **1000x** - guard lives in cleaning |

## Integration checks
- No duplicate IDs remain after cleaning.
- Units are standardised: all volumes in m3 and all energy in kWh.
- Credit-eligible records have no nulls and no negatives.
- EV implied power is at or below 1.1x the charger rating.
- Biogas creditable volume plus volume sent to the upgrader equals total volume (no double count).
- RNG vehicle volume is at or below injection, and injection is at or below production.
- Quarantined records earn 0 credits.
- Recall against the injected defects is 100% for every defect type.
- Reconciliation flags the 5 material client errors and the missing P18 Q3 report.

## Cross-implementation tests
| Comparison | Result |
|---|---|
| Excel formulas vs Python, 264 project-month rows | 264 PASS (tolerance 0.5%) |
| SQL vs Python, EV by project (Q07) | 8/8 PASS (< 0.01 t) |
| SQL vs Python, biogas s.95 & RNG s.95 (Q08) | match to 3 decimals |
| Excel reconciliation vs Python reconciliation | identical: 48 OK / 15 explained / 11 zero / 5 investigate |

## Discrepancies investigated during development
1. **L2 sessions exceeded the charger rating.** The generator applied a winter factor and noise
   without a cap, so some sessions drew more power than the charger allows. Fixed at the source,
   and the physics rule now separates unit errors (more than 20x the rating) from implausible
   values (1.1x-20x).
2. **Zero-production RNG days were flagged as outliers.** The two-sided robust z-score treated
   downtime as an anomaly. Changed to a high-side test, and downtime is now logged as Info.
3. **Reconciliation raised false alarms of about 1-2%.** The cause was quarantined records and
   unparseable dates. Added date recovery and a quarantine add-back.
4. **The biogas seasonality had the wrong sign.** Summer production came out lowest. Corrected
   so that warmer digesters produce more gas.
