# AI-assisted work log

The project used an AI assistant for research, code drafting, formula troubleshooting and
documentation. Every AI output was treated as a draft. This log records what each output was
checked against.

| Area | What AI did | How it was validated |
|---|---|---|
| Regulatory research | Located the CFR schedules, sections and ECCC market reports | Every value was read off the Justice Laws pages listed in `regulatory_references.md`. Values that could not be confirmed (Specifications EER, NG CI) are labelled ASSUMPTION. |
| Credit formulas | Drafted the Python functions for ss.95, 96, 99, 101 and 102 | Hand-worked test cases (TC-01 to TC-13). The same formulas were re-implemented separately in Excel and SQL, and the three results match. |
| Data cleaning rules | Proposed the detection rules | Scored against a ground-truth defect ledger: recall and false positives were measured, not assumed. Three rules were changed after the test found errors (see calculation_test_cases.md). |
| Excel formulas | Drafted the INDEX/MATCH, SUMIFS and IFERROR logic | Recalculated with LibreOffice: 0 errors across 4,500+ formulas. Every calc row is compared with the Python result. |
| SQL | Drafted the queries | Run against MariaDB 10.11 on the loaded data. The recalculation queries are checked against Python. |
| Documentation | Drafted the text | Reviewed for claims that the data does not support. |

## Things AI got wrong that the tests caught
- It treated zero-output downtime days as outliers.
- It inferred "Wh mislabelled as kWh" from any power exceedance. That would have silently
  divided legitimate values by 1000.
- It reversed the sign of the biogas seasonality.
- It wrote a first SQL draft with a CROSS JOIN fan-out that multiplied credits by 4.

## Confidentiality practice
No client data was pasted into AI tools. All data in this project is synthetic. In a real role,
only anonymised or public material would go into external AI tools, under company policy.
