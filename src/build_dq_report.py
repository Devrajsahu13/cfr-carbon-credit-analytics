"""Write human-readable Markdown reports from the pipeline outputs."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "reports"
BANNER = "> **SIMULATED DATA - ESTIMATED CREDITS ONLY.** Not a regulatory submission. " \
         "Regulatory parameters are real (SOR/2022-140); operational data and clients are fictional.\n"


def md(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False)


def dq_report():
    iss = pd.read_csv(R / "data_quality/data_quality_issue_log.csv")
    rec = pd.read_csv(R / "data_quality/detection_recall_vs_injected.csv")
    by = iss.groupby(["table", "issue_type", "severity"]).size().rename("count").reset_index() \
        .sort_values(["table", "count"], ascending=[True, False])
    act = iss.groupby("action_taken").size().rename("count").reset_index().sort_values("count", ascending=False).head(15)
    txt = f"""# Data Quality Report - 2025 compliance period

{BANNER}
**Issues logged:** {len(iss):,}  |  **High severity:** {(iss.severity == 'High').sum():,}  |  **Tables checked:** {iss.table.nunique()}

## Issues by table and type
{md(by)}

## Actions taken (top 15)
{md(act)}

## Detection test - recall against the injected-defect ledger
The generator records every defect it injects (`data/raw/_injected_defects.csv`).
The validator never reads that file; it is only used afterwards to score detection.

{md(rec)}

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
"""
    (R / "data_quality/DATA_QUALITY_REPORT.md").write_text(txt)


def annual_and_quarterly():
    a = pd.read_csv(R / "annual/annual_credit_creation_2025.csv")
    rec = pd.read_csv(R / "annual/client_estimate_reconciliation_2025.csv")
    cols = ["project_id", "client", "province", "credit_pathway", "cfr_section", "registration_status",
            "credits_t", "value_base_cad"]
    a2 = a[cols].copy()
    a2["credits_t"] = a2.credits_t.map("{:,.1f}".format)
    a2["value_base_cad"] = a2.value_base_cad.map("${:,.0f}".format)
    inv = rec[rec.reconciliation_status.isin(["Investigate", "Missing client report"])][
        ["project_id", "reporting_period", "client_estimated_credits", "calculated_credits", "variance_pct",
         "reconciliation_status", "suspected_root_cause"]].round(2)
    tot_reg = a.loc[a.registration_status == "Registered", "credits_t"].sum()
    tot_pot = a.loc[a.registration_status != "Registered", "credits_t"].sum()
    vals = {c: a.loc[a.registration_status == "Registered", c].sum() for c in a.columns if c.startswith("value_")}
    txt = f"""# Annual Credit-Creation Summary - Compliance Period 2025 (s.120 template)

{BANNER}
Due date for the real report: **April 30, 2026** (s.120(1)).

| Metric | Value |
|---|---|
| Estimated credits, registered projects | {tot_reg:,.0f} t CO2e |
| Potential credits, projects pending registration | {tot_pot:,.0f} t CO2e |
| Value - Low (${133:.2f}, 2022-23 avg) | ${vals['value_low_cad']:,.0f} |
| Value - Base (${142.19:.2f}, Q2 2025 avg) | ${vals['value_base_cad']:,.0f} |
| Value - High (${157.07:.2f}, 2024 avg) | ${vals['value_high_cad']:,.0f} |
| Value - Ceiling ($350, compliance fund) | ${vals['value_ceiling_cad']:,.0f} |

## Credits by project
{md(a2)}

## Reconciliation exceptions vs client estimates
{md(inv)}

## Key findings
1. RNG projects produce most of the credits because volumes are large; pipeline RNG is
   credited against the gaseous reference (67.8), vehicle RNG against the liquid reference.
2. EV charging in AB, SK and NS creates **zero** credits under the statutory EER of 2.5,
   because 2.5 x 86.6 = 216.5 g/MJ is below or near those grid intensities (218, 237, 224).
   Electing the Specifications EER changes that - verify the published value before relying on it.
3. Biogas CHP credits under s.96 are only positive where the provincial CI (capped at 96)
   exceeds the CI of the biogas electricity, so they work in AB/SK/NS but not in BC/QC/MB/ON.
4. One client counted biogas that its own upgrader then turned into RNG - a direct
   double-count that s.95(2) prohibits.
"""
    (R / "annual/ANNUAL_SUMMARY_2025.md").write_text(txt)

    for f in sorted((R / "quarterly").glob("quarterly_credit_creation_2025_Q*.csv")):
        q = pd.read_csv(f)
        qq = f.stem[-2:]
        t = q[["project_id", "client", "province", "cfr_section", "quantity", "quantity_unit", "credits_t",
               "quarantined_records", "registration_status"]].round(1)
        txt = f"""# Quarterly Credit-Creation Report - 2025 {qq} (s.121 template)

{BANNER}
Submission deadline: **{q.deadline.iloc[0]}** (s.121(1)).
Total estimated credits (registered): **{q.loc[q.registration_status == 'Registered', 'credits_t'].sum():,.1f} t**

{md(t)}
"""
        (R / "quarterly" / f"{f.stem}.md").write_text(txt)


if __name__ == "__main__":
    dq_report()
    annual_and_quarterly()
    print("Markdown reports written.")
