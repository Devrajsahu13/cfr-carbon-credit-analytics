# Assumptions log

| ID | Assumption | Value | Why | Impact if wrong | Where |
|---|---|---|---|---|---|
| A-01 | All operational data is synthetic | - | No public per-project CFR data exists | Results are illustrative only | generate_data.py |
| A-02 | Project CIs (biogas 15-25, RNG 10-40 gCO2e/MJ) | per project | Typical ranges; real values need s.85 approval | Credits scale linearly with CIdiff | projects.csv `assumed_ci_gco2e_mj` |
| A-03 | Statutory EER 2.5 as base case | 2.5 | Written in s.101(2); conservative | Understates EV credits; AB/SK/NS show zero | cfr_params.py |
| A-04 | Specifications EER scenario | LDV 3.4 / HDV 5.0 | Placeholder pending the current Specifications | Scenario uplift only | cfr_params.py |
| A-05 | Fossil natural gas CI = 67.8 for s.99(3) CIdiff2 | 67.8 | Unknown s.75(6) value; sets CIdiff2 = 0 | Conservative for RNG-to-vehicle credits | cfr_params.py |
| A-06 | Schedule 2 default energy density used, not measured | 18.57 / 38 | Allowed by s.95(4); simpler to verify | Measured density shown for comparison | credit_engine.py |
| A-07 | s.96 provincial CI = MIN(Sch.6, 96); the Specifications value is not modelled | - | Specifications value not retrieved | Could lower s.96 credits further | credit_engine.py |
| A-08 | Each EV project is a single creator type (s.101 or s.102) | - | Simplification | None on totals | projects.csv |
| A-09 | Compliance period = calendar 2025 | 2025 | Latest complete year | - | all |
| A-10 | Growth 2026: biogas 0%, RNG +3%, EV +15% | - | Illustrative | Forecast moves proportionally | Forecast_2026 sheet / calculate_credits.py |
| A-11 | Price scenarios from published ECCC averages | $133 / $142.19 / $157.07 / $350 | Public data | Revenue range only | cfr_params.py |
| A-12 | Materiality 1% or 0.5 t; Excel-vs-Python tolerance 0.5% | - | QA judgement | Small errors may pass (see methodology s.6) | calculate_credits.py, Parameters sheet |
| A-13 | Quarantined records add back at the project-quarter average for reconciliation only | - | Avoids false alarms | Not used in reported credits | calculate_credits.py |
| A-14 | Projects pending registration are shown as "Potential" | P06, P20 | Credits cannot be created before registration | Excluded from creatable totals | all reports |
