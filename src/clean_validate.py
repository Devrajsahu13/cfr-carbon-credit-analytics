"""
Clean, validate and integrate the raw datasets.

Policy (documented in docs/methodology.md):
  * Never silently change a value: every correction is logged to the issue log
    with original and corrected values.
  * Quantities that feed a credit calculation are NOT imputed. A record with a
    missing / negative / outlier credit quantity is quarantined
    (credit_eligible = False) until the client confirms the value.
  * Non-credit fields (e.g. methane %, revenue) may be imputed with the
    project-month median for analytics, and are flagged "imputed".

Run:  python src/clean_validate.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN, DQ = ROOT / "data/raw", ROOT / "data/cleaned", ROOT / "reports/data_quality"
YEAR = 2025
FT3_PER_M3 = 35.3147
ISSUES: list[dict] = []


def issue(table, rid, col, itype, severity, action, orig=None, new=None):
    ISSUES.append(dict(table=table, record_id=rid, column=col, issue_type=itype, severity=severity,
                       action_taken=action, original_value=orig, corrected_value=new))


def add_flag(df, mask, flag):
    df.loc[mask, "dq_flags"] = df.loc[mask, "dq_flags"].where(df.loc[mask, "dq_flags"] == "", df.loc[mask, "dq_flags"] + ";") + flag


# ------------------------------------------------------------------ generic steps
def drop_exact_duplicates(df, table, id_col):
    dup = df.duplicated(keep="first")
    for rid in df.loc[dup, id_col]:
        issue(table, rid, "*", "duplicate_record", "Medium", "Removed exact duplicate row")
    df = df.loc[~dup].copy()
    # same id but different content -> conflicting duplicate (keep first, flag)
    conf = df.duplicated(subset=[id_col], keep="first")
    for rid in df.loc[conf, id_col]:
        issue(table, rid, "*", "conflicting_duplicate_id", "High", "Removed later version; needs client confirmation")
    return df.loc[~conf].reset_index(drop=True)


def parse_dates(df, table, id_col, col, fmt, recover=None):
    """Parse dates strictly. Invalid / out-of-period dates are first passed to a
    table-specific recovery rule; anything still unresolved is quarantined."""
    raw = df[col].copy()
    parsed = pd.to_datetime(df[col], format=fmt, errors="coerce")
    bad = parsed.isna() | (parsed.dt.year != YEAR)
    df[col] = parsed.where(~bad)
    if recover is not None:
        rec = recover(df, bad)
        fixed = bad & rec.notna()
        for i in df.index[fixed]:
            issue(table, df.at[i, id_col], col, "invalid_date", "Medium",
                  "Recovered from record sequence / timestamps", raw[i], str(rec[i]))
        df.loc[fixed, col] = rec[fixed]
        add_flag(df, fixed, "date_recovered")
        bad = bad & ~fixed
    for i in df.index[bad]:
        issue(table, df.at[i, id_col], col, "invalid_date", "High", "Quarantined - date not recoverable", raw[i])
    add_flag(df, bad, "invalid_date")
    df.loc[bad, "credit_eligible"] = False
    return df


def recover_daily(df, bad):
    """Daily series: record_ids are sequential by date within a project, so a bad
    date can be rebuilt from its neighbours if they are exactly 2 days apart."""
    out = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    s = df.sort_values("record_id")
    for pid, g in s.groupby("project_id"):
        idx = g.index.tolist()
        for k, i in enumerate(idx):
            if not bad[i] or k == 0 or k == len(idx) - 1:
                continue
            prev_d, next_d = df.at[idx[k - 1], "record_date"], df.at[idx[k + 1], "record_date"]
            if pd.notna(prev_d) and pd.notna(next_d) and (next_d - prev_d).days == 2:
                out[i] = prev_d + pd.Timedelta(days=1)
    return out


def recover_ev(df, bad):
    """EV sessions: start = end - duration when the end timestamp is valid."""
    end = pd.to_datetime(df["session_end"], format="%Y-%m-%d %H:%M", errors="coerce")
    est = (end - pd.to_timedelta(df["duration_min"], unit="m")).dt.floor("min")
    return est.where(end.notna() & df["duration_min"].notna() & (est.dt.year == YEAR))


def negatives(df, table, id_col, cols, credit_cols):
    for c in cols:
        m = df[c] < 0
        for _, r in df.loc[m].iterrows():
            issue(table, r[id_col], c, "negative_value", "High",
                  "Set to null; record quarantined" if c in credit_cols else "Set to null; imputed", r[c])
        df.loc[m, c] = np.nan
        add_flag(df, m, f"negative_{c}")
        if c in credit_cols:
            df.loc[m, "credit_eligible"] = False
    return df


def robust_outliers(df, table, id_col, cols, group="project_id", z=6.0):
    for c in cols:
        med = df.groupby(group)[c].transform("median")
        mad = df.groupby(group)[c].transform(lambda s: (s - s.median()).abs().median())
        rz = 0.6745 * (df[c] - med) / mad.replace(0, np.nan)
        # High-side only: zero/low days are operational downtime, logged separately
        m = rz > z
        zero = df[c].eq(0)
        for _, r in df.loc[zero].iterrows():
            issue(table, r[id_col], c, "zero_value_downtime", "Info", "Kept - zero output (downtime); no credits")
        for _, r in df.loc[m].iterrows():
            issue(table, r[id_col], c, "outlier", "High",
                  f"Quarantined - robust z > {z}; investigate with client", r[c])
        add_flag(df, m, f"outlier_{c}")
        df.loc[m, "credit_eligible"] = False
    return df


def missing_credit_qty(df, table, id_col, cols):
    for c in cols:
        m = df[c].isna() & df["credit_eligible"]
        for _, r in df.loc[m].iterrows():
            issue(table, r[id_col], c, "missing_value", "High", "Quarantined - credit quantity missing, not imputed")
        add_flag(df, m, f"missing_{c}")
        df.loc[m, "credit_eligible"] = False
    return df


def impute(df, table, id_col, cols, date_col):
    month = df[date_col].dt.month
    for c in cols:
        m = df[c].isna()
        if not m.any():
            continue
        med = df.groupby([df["project_id"], month])[c].transform("median")
        for i in df.index[m]:
            issue(table, df.at[i, id_col], c, "missing_value", "Low", "Imputed project-month median (analytics only)",
                  None, round(med[i], 3) if pd.notna(med[i]) else None)
        df.loc[m, c] = med[m]
        add_flag(df, m, f"imputed_{c}")
    return df


# ------------------------------------------------------------------ tables
def clean_biogas():
    t = "biogas_production"
    df = pd.read_csv(RAW / "biogas_production.csv")
    df["dq_flags"], df["credit_eligible"] = "", True
    df = drop_exact_duplicates(df, t, "record_id")
    df = parse_dates(df, t, "record_id", "record_date", "%Y-%m-%d", recover_daily)
    ft = df["volume_unit"].eq("ft3")
    for _, r in df.loc[ft].iterrows():
        issue(t, r.record_id, "biogas_m3", "incorrect_unit", "Medium", "Converted ft3 -> m3 (/35.3147)",
              r.biogas_m3, round(r.biogas_m3 / FT3_PER_M3, 1))
    df.loc[ft, "biogas_m3"] = (df.loc[ft, "biogas_m3"] / FT3_PER_M3).round(1)
    df.loc[ft, "volume_unit"] = "m3"
    add_flag(df, ft, "unit_converted_ft3")
    df = negatives(df, t, "record_id", ["electricity_consumed_kwh", "feedstock_tonnes", "biogas_m3"], ["biogas_m3"])
    df = robust_outliers(df, t, "record_id", ["biogas_m3", "feedstock_tonnes"])
    df = missing_credit_qty(df, t, "record_id", ["biogas_m3"])
    # methane % outside physical range
    m = ~df["methane_pct"].between(40, 80) & df["methane_pct"].notna()
    for _, r in df.loc[m].iterrows():
        issue(t, r.record_id, "methane_pct", "out_of_range", "Medium", "Set to null; imputed", r.methane_pct)
    df.loc[m, "methane_pct"] = np.nan
    df = impute(df, t, "record_id", ["methane_pct", "feedstock_tonnes", "electricity_consumed_kwh"], "record_date")
    # double counting guard - biogas sent to an RNG upgrader cannot earn s.95 biogas credits (s.95(2))
    df["biogas_creditable_m3"] = (df["biogas_m3"] - df["biogas_to_upgrader_m3"].fillna(0)).clip(lower=0)
    df["measured_energy_mj"] = df["biogas_m3"] * df["methane_pct"] / 100 * 35.8
    return df


def clean_rng():
    t = "rng_production"
    df = pd.read_csv(RAW / "rng_production.csv")
    df["dq_flags"], df["credit_eligible"] = "", True
    df = drop_exact_duplicates(df, t, "record_id")
    df = parse_dates(df, t, "record_id", "record_date", "%Y-%m-%d", recover_daily)
    df = negatives(df, t, "record_id", ["electricity_consumed_kwh", "transport_diesel_l", "rng_produced_m3",
                                        "pipeline_injection_m3"], ["rng_produced_m3", "pipeline_injection_m3"])
    df = robust_outliers(df, t, "record_id", ["rng_produced_m3", "production_cost_cad"])
    # missing production can be back-filled from injection (metered) when injection is present
    m = df.rng_produced_m3.isna() & df.pipeline_injection_m3.notna() & df.credit_eligible
    for _, r in df.loc[m].iterrows():
        issue(t, r.record_id, "rng_produced_m3", "missing_value", "Medium",
              "Back-filled from metered pipeline injection", None, r.pipeline_injection_m3)
    df.loc[m, "rng_produced_m3"] = df.loc[m, "pipeline_injection_m3"]
    add_flag(df, m, "backfilled_rng_from_injection")
    df = missing_credit_qty(df, t, "record_id", ["rng_produced_m3", "pipeline_injection_m3"])
    # injection cannot exceed production (+1% meter tolerance) -> cap (conservative)
    m = df.pipeline_injection_m3 > df.rng_produced_m3 * 1.01
    for _, r in df.loc[m].iterrows():
        issue(t, r.record_id, "pipeline_injection_m3", "injection_exceeds_production", "High",
              "Capped injection at production; possible double claim", r.pipeline_injection_m3, r.rng_produced_m3)
    df.loc[m, "pipeline_injection_m3"] = df.loc[m, "rng_produced_m3"]
    add_flag(df, m, "injection_capped")
    # vehicle volume cannot exceed injected volume
    m = df.vehicle_fuel_dispensed_m3 > df.pipeline_injection_m3 * 1.01
    for _, r in df.loc[m].iterrows():
        issue(t, r.record_id, "vehicle_fuel_dispensed_m3", "vehicle_exceeds_injection", "High",
              "Capped at injection", r.vehicle_fuel_dispensed_m3, r.pipeline_injection_m3)
    df.loc[m, "vehicle_fuel_dispensed_m3"] = df.loc[m, "pipeline_injection_m3"]
    # energy content recalculation check (Schedule 2: 38 MJ/m3)
    expected = df.rng_produced_m3 * 38.0
    m = (df.energy_content_mj - expected).abs() > 0.02 * expected
    for _, r in df.loc[m & df.energy_content_mj.notna()].iterrows():
        issue(t, r.record_id, "energy_content_mj", "calculation_discrepancy", "Medium",
              "Recalculated as rng_produced_m3 x 38 MJ/m3", r.energy_content_mj, round(r.rng_produced_m3 * 38, 0))
    df.loc[m | df.energy_content_mj.isna(), "energy_content_mj"] = expected.round(0)
    add_flag(df, m, "energy_recalculated")
    m = ~df.methane_purity_pct.between(90, 100) & df.methane_purity_pct.notna()
    df.loc[m, "methane_purity_pct"] = np.nan
    df = impute(df, t, "record_id", ["methane_purity_pct", "production_cost_cad", "electricity_consumed_kwh",
                                     "transport_diesel_l"], "record_date")
    return df


def clean_ev(stations):
    t = "ev_charging_sessions"
    df = pd.read_csv(RAW / "ev_charging_sessions.csv")
    df["dq_flags"], df["credit_eligible"] = "", True
    df = drop_exact_duplicates(df, t, "session_id")
    df = parse_dates(df, t, "session_id", "session_start", "%Y-%m-%d %H:%M", recover_ev)
    df["session_end"] = pd.to_datetime(df.session_end, format="%Y-%m-%d %H:%M", errors="coerce")
    wh = df.energy_unit.eq("Wh")
    for _, r in df.loc[wh].iterrows():
        issue(t, r.session_id, "energy_delivered", "incorrect_unit", "Medium", "Converted Wh -> kWh",
              r.energy_delivered, round(r.energy_delivered / 1000, 3))
    df.loc[wh, "energy_delivered"] /= 1000
    df.loc[wh, "energy_unit"] = "kWh"
    add_flag(df, wh, "unit_converted_wh")
    df = negatives(df, t, "session_id", ["energy_delivered", "duration_min"], ["energy_delivered"])
    # recompute missing duration from timestamps
    calc_dur = (df.session_end - df.session_start).dt.total_seconds() / 60
    m = df.duration_min.isna() & calc_dur.notna()
    for i in df.index[m]:
        issue(t, df.at[i, "session_id"], "duration_min", "missing_value", "Low", "Recomputed from timestamps",
              None, round(calc_dur[i], 1))
    df.loc[m, "duration_min"] = calc_dur[m].round(1)
    # physics check: implied average power vs charger rating -> catches mislabelled Wh
    df = df.merge(stations[["station_id", "rated_kw", "charger_type"]], on="station_id", how="left")
    implied_kw = df.energy_delivered / (df.duration_min / 60)
    # A Wh value mislabelled as kWh is ~1000x too large, so implied power is
    # hundreds of times the rating. Moderate exceedances (1.1x-20x) are treated
    # as outliers, not unit errors, so they are quarantined rather than rescaled.
    fixable = implied_kw > df.rated_kw * 20
    for _, r in df.loc[fixable].iterrows():
        issue(t, r.session_id, "energy_delivered", "incorrect_unit", "High",
              "Implied power > charger rating; value is Wh labelled kWh -> /1000", r.energy_delivered,
              round(r.energy_delivered / 1000, 3))
    df.loc[fixable, "energy_delivered"] /= 1000
    add_flag(df, fixable, "unit_inferred_wh")
    still = (df.energy_delivered / (df.duration_min / 60)) > df.rated_kw * 1.1
    for _, r in df.loc[still].iterrows():
        issue(t, r.session_id, "energy_delivered", "physically_implausible", "High",
              "Quarantined - exceeds charger capability", r.energy_delivered)
    add_flag(df, still, "implausible_power")
    df.loc[still, "credit_eligible"] = False
    df = robust_outliers(df, t, "session_id", ["energy_delivered"], group="station_id", z=8)
    df = missing_credit_qty(df, t, "session_id", ["energy_delivered"])
    df = impute(df, t, "session_id", ["charging_revenue_cad"], "session_start")
    return df


def score_against_ground_truth(issues: pd.DataFrame) -> pd.DataFrame:
    """Compare detected issues with the injected-defect ledger (recall by type)."""
    gt = pd.read_csv(RAW / "_injected_defects.csv")
    gt = gt[gt.table != "regulatory_reports"]
    det = issues[["table", "record_id"]].drop_duplicates().assign(found=True)
    m = gt.merge(det, on=["table", "record_id"], how="left")
    m["found"] = m["found"].fillna(False).astype(bool)
    return m.groupby("defect_type").agg(injected=("found", "size"), detected=("found", "sum")) \
        .assign(recall_pct=lambda x: (100 * x.detected / x.injected).round(1)).reset_index()


def main():
    CLEAN.mkdir(parents=True, exist_ok=True); DQ.mkdir(parents=True, exist_ok=True)
    clients = pd.read_csv(RAW / "clients.csv")
    projects = pd.read_csv(RAW / "projects.csv")
    stations = pd.read_csv(RAW / "ev_stations.csv")
    reg = pd.read_csv(RAW / "regulatory_reports.csv")

    bio, rng_, ev = clean_biogas(), clean_rng(), clean_ev(stations)

    # Cross-table checks ----------------------------------------------------
    # 1. Shared facility between biogas and RNG projects -> double-counting reconciliation
    shared = set(bio.facility_id) & set(rng_.facility_id)
    recon = []
    for fac in shared:
        b = bio[bio.facility_id == fac].groupby("record_date").biogas_to_upgrader_m3.sum()
        r = rng_[rng_.facility_id == fac].groupby("record_date").raw_biogas_input_m3.sum()
        j = pd.concat([b, r], axis=1, sort=True).dropna()
        diff = (j.biogas_to_upgrader_m3 - j.raw_biogas_input_m3).abs().sum() / j.raw_biogas_input_m3.sum()
        recon.append(dict(facility_id=fac, days=len(j), biogas_sent_m3=j.biogas_to_upgrader_m3.sum(),
                          rng_raw_input_m3=j.raw_biogas_input_m3.sum(), abs_mismatch_pct=round(100 * diff, 2)))
        issue("cross_table", fac, "biogas_to_upgrader_m3", "shared_facility_double_count_risk", "High",
              "Upgrader volumes excluded from biogas s.95 credits (s.95(2)); RNG credited under RNG project")
    # 2. EV sessions for stations with no station master record
    orphan = ~ev.station_id.isin(stations.station_id)
    for sid in ev.loc[orphan, "session_id"]:
        issue("ev_charging_sessions", sid, "station_id", "orphan_station", "High", "Quarantined")
    ev.loc[orphan, "credit_eligible"] = False
    # 3. Projects not registered -> credits are potential, not creatable
    unreg = projects.loc[projects.registration_status != "Registered", "project_id"].tolist()
    for p in unreg:
        issue("projects", p, "registration_status", "not_registered", "High",
              "Credits reported as 'potential' only until registration under the CFR")
    # 4. Missing regulatory report rows
    expected = pd.MultiIndex.from_product([projects.project_id, [f"{YEAR}-Q{q}" for q in range(1, 5)]])
    have = pd.MultiIndex.from_frame(reg[["project_id", "reporting_period"]])
    for p, q in expected.difference(have):
        issue("regulatory_reports", f"{p} {q}", "*", "missing_record", "High", "Report row missing - request from client")
    # 5. Late / documentation gaps
    reg["submission_deadline"] = pd.to_datetime(reg.submission_deadline)
    reg["submitted_date"] = pd.to_datetime(reg.submitted_date)
    reg["days_late"] = (reg.submitted_date - reg.submission_deadline).dt.days.clip(lower=0)
    for _, r in reg[reg.days_late > 0].iterrows():
        issue("regulatory_reports", r.report_id, "submitted_date", "late_submission", "Medium",
              f"Submitted {int(r.days_late)} days after s.121 deadline")
    for _, r in reg[reg.supporting_documentation != "Complete"].iterrows():
        issue("regulatory_reports", r.report_id, "supporting_documentation", "documentation_gap", "Medium",
              r.supporting_documentation)

    issues = pd.DataFrame(ISSUES)
    # Write outputs ------------------------------------------------------------
    clients.to_csv(CLEAN / "clients.csv", index=False)
    projects.to_csv(CLEAN / "projects.csv", index=False)
    stations.to_csv(CLEAN / "ev_stations.csv", index=False)
    bio.to_csv(CLEAN / "biogas_production.csv", index=False, date_format="%Y-%m-%d")
    rng_.to_csv(CLEAN / "rng_production.csv", index=False, date_format="%Y-%m-%d")
    ev.drop(columns=["rated_kw", "charger_type"]).to_csv(CLEAN / "ev_charging_sessions.csv", index=False,
                                                          date_format="%Y-%m-%d %H:%M")
    reg.to_csv(CLEAN / "regulatory_reports.csv", index=False, date_format="%Y-%m-%d")
    issues.to_csv(DQ / "data_quality_issue_log.csv", index=False)
    pd.DataFrame(recon).to_csv(DQ / "shared_facility_reconciliation.csv", index=False)
    score = score_against_ground_truth(issues)
    score.to_csv(DQ / "detection_recall_vs_injected.csv", index=False)

    summ = issues.groupby(["table", "issue_type", "severity"]).size().rename("count").reset_index()
    summ.to_csv(DQ / "data_quality_summary.csv", index=False)
    rows = {"biogas": (len(bio), bio.credit_eligible.sum()), "rng": (len(rng_), rng_.credit_eligible.sum()),
            "ev": (len(ev), ev.credit_eligible.sum())}
    print("Issues logged:", len(issues))
    print(summ.groupby("issue_type")["count"].sum().sort_values(ascending=False).to_string())
    print("\nRows (clean, credit-eligible):", rows)
    print("\nDetection recall vs injected defects:\n", score.to_string(index=False))
    print("\nShared facility reconciliation:\n", pd.DataFrame(recon).to_string(index=False))


if __name__ == "__main__":
    main()
