"""
Calculate estimated CFR credits from the cleaned data, reconcile them against
client-prepared estimates, forecast 2026, and export the Power BI star schema.

ALL CREDIT FIGURES ARE ESTIMATES ON SIMULATED DATA.

Run:  python src/calculate_credits.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import cfr_params as P  # noqa: E402
import credit_engine as CE  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CLEAN, PBI = ROOT / "data/cleaned", ROOT / "data/powerbi"
REPORTS = ROOT / "reports"
YEAR, FORECAST_YEAR = 2025, 2026
GROWTH_ASSUMPTION = {"Biogas": 0.00, "RNG": 0.03, "EV": 0.15}  # ASSUMPTION - see docs/assumptions_log.md
HDV_VEHICLES = {"Transit e-bus"}


def load():
    d = {n: pd.read_csv(CLEAN / f"{n}.csv") for n in
         ["clients", "projects", "ev_stations", "biogas_production", "rng_production",
          "ev_charging_sessions", "regulatory_reports"]}
    d["biogas_production"]["record_date"] = pd.to_datetime(d["biogas_production"].record_date)
    d["rng_production"]["record_date"] = pd.to_datetime(d["rng_production"].record_date)
    d["ev_charging_sessions"]["session_start"] = pd.to_datetime(d["ev_charging_sessions"].session_start)
    return d


def credits_fact(d) -> pd.DataFrame:
    pj = d["projects"].set_index("project_id")
    rows = []
    # ---- biogas
    for r in d["biogas_production"].itertuples():
        if pd.isna(r.record_date):
            continue
        p = pj.loc[r.project_id]
        ci = p.assumed_ci_gco2e_mj
        if p.pathway == "BIOGAS_S95":
            qty = r.biogas_creditable_m3
            cr = CE.biogas_s95_credits(qty, ci) if r.credit_eligible else 0.0
            energy = qty * P.ENERGY_DENSITY["biogas_MJ_per_m3"]
            rows.append((r.record_id, r.project_id, r.record_date, p.pathway, qty, "m3 biogas", energy, ci,
                         P.REFERENCE_CI_GASEOUS, 1.0, P.REFERENCE_CI_GASEOUS - ci, cr, cr, r.credit_eligible))
        else:
            e = r.electricity_generated_kwh * 3.6
            ci_e = CE.biogas_electricity_ci(ci, r.biogas_m3, e) if r.credit_eligible else np.nan
            ref = CE.provincial_ci_for_s96(p.province)
            cr = CE.biogas_s96_credits(r.biogas_m3, ci, e, e, p.province) if r.credit_eligible else 0.0
            rows.append((r.record_id, r.project_id, r.record_date, p.pathway, e, "MJ electricity", e, ci_e,
                         ref, 1.0, ref - ci_e if r.credit_eligible else np.nan, cr, cr, r.credit_eligible))
    # ---- RNG (vehicle volume under s.99(3); remainder under s.95 - never both)
    for r in d["rng_production"].itertuples():
        if pd.isna(r.record_date):
            continue
        p = pj.loc[r.project_id]
        ci = p.assumed_ci_gco2e_mj
        veh = r.vehicle_fuel_dispensed_m3 if p.pathway == "RNG_S99" else 0.0
        pipe = max(r.pipeline_injection_m3 - veh, 0) if pd.notna(r.pipeline_injection_m3) else 0
        ok = r.credit_eligible
        if veh > 0:
            cr = CE.rng_vehicle_s99_credits(veh, ci, YEAR) if ok else 0.0
            ref = P.REFERENCE_CI_LIQUID[YEAR]
            rows.append((r.record_id + "-V", r.project_id, r.record_date, "RNG_S99", veh, "m3 RNG to vehicles",
                         veh * 38, ci, ref, 1.0, ref - ci, cr, cr, ok))
        cr = CE.rng_s95_credits(pipe, ci) if ok else 0.0
        rows.append((r.record_id + "-P", r.project_id, r.record_date, "RNG_S95", pipe, "m3 RNG pipeline",
                     pipe * 38, ci, P.REFERENCE_CI_GASEOUS, 1.0, P.REFERENCE_CI_GASEOUS - ci, cr, cr, ok))
    # ---- EV (base: statutory EER 2.5; scenario: Specifications EER - ASSUMPTION)
    ev = d["ev_charging_sessions"]
    for r in ev.itertuples():
        if pd.isna(r.session_start):
            continue
        p = pj.loc[r.project_id]
        kwh = r.energy_delivered if r.credit_eligible else 0.0
        ci_e = P.PROVINCIAL_ELECTRICITY_CI[p.province]
        ref = P.REFERENCE_CI_LIQUID[YEAR]
        eer_s = P.EER_SPECIFICATIONS_SCENARIO["HDV" if r.vehicle_type in HDV_VEHICLES else "LDV"]
        cr = CE.ev_credits(kwh, p.province, YEAR)
        cr_s = CE.ev_credits(kwh, p.province, YEAR, eer=eer_s)
        rows.append((r.session_id, r.project_id, r.session_start.normalize(), p.pathway, kwh, "kWh",
                     kwh * 3.6, ci_e, ref, 2.5, 2.5 * ref - ci_e, cr, cr_s, r.credit_eligible))
    f = pd.DataFrame(rows, columns=["source_record_id", "project_id", "activity_date", "credit_pathway",
                                    "quantity", "quantity_unit", "energy_mj", "ci_fuel_gco2e_mj",
                                    "ci_reference_gco2e_mj", "eer", "ci_diff", "credits_base_t",
                                    "credits_eer_scenario_t", "credit_eligible"])
    f["credit_status"] = np.where(f.project_id.map(pj.registration_status) == "Registered",
                                  "Creatable (registered)", "Potential (not registered)")
    f.loc[~f.credit_eligible.astype(bool), "credit_status"] = "Quarantined (data issue)"
    f["quarter"] = "Q" + f.activity_date.dt.quarter.astype(str)
    f["month"] = f.activity_date.dt.to_period("M").astype(str)
    return f


# ----------------------------------------------------------------- reconciliation
def alt_factors(p, q, d):
    """Diagnostic re-calculations used to explain client variances."""
    prov, ci = p.province, p.assumed_ci_gco2e_mj
    out = {}
    if p.project_type == "EV":
        base = 2.5 * P.REFERENCE_CI_LIQUID[YEAR] - P.PROVINCIAL_ELECTRICITY_CI[prov]
        if base > 0:
            out["Used prior-year (2024) reference CI"] = (2.5 * P.REFERENCE_CI_LIQUID[2024] - P.PROVINCIAL_ELECTRICITY_CI[prov]) / base
            out["Used EER 3.4 without documented election"] = (3.4 * P.REFERENCE_CI_LIQUID[YEAR] - P.PROVINCIAL_ELECTRICITY_CI[prov]) / base
            out["kWh entered in Wh (x1000)"] = 1000.0
    if p.pathway == "RNG_S95":
        out["Applied liquid-class reference CI to pipeline RNG"] = (P.REFERENCE_CI_LIQUID[YEAR] - ci) / (P.REFERENCE_CI_GASEOUS - ci)
    if p.pathway == "BIOGAS_S95":
        b = d["biogas_production"]
        g = b[(b.project_id == p.name) & (b.record_date.dt.quarter == q) & b.credit_eligible.astype(bool)]
        if g.biogas_to_upgrader_m3.sum() > 0:
            out["Included biogas sent to RNG upgrader (s.95(2) double count)"] = g.biogas_m3.sum() / g.biogas_creditable_m3.sum()
    if p.pathway == "BIOGAS_S96":
        b = d["biogas_production"]
        g = b[(b.project_id == p.name) & (b.record_date.dt.quarter == q) & b.credit_eligible.astype(bool)]
        e = g.electricity_generated_kwh.sum() * 3.6
        ci_e = CE.biogas_electricity_ci(ci, g.biogas_m3.sum(), e)
        capped = CE.provincial_ci_for_s96(prov) - ci_e
        if capped > 0:
            out["Used uncapped provincial CI (ignored s.96(4) 96 g/MJ cap)"] = (P.PROVINCIAL_ELECTRICITY_CI[prov] - ci_e) / capped
    return out


def reconcile(f, d) -> pd.DataFrame:
    """Compare our calculation with the client's quarterly estimate.

    Our figure excludes quarantined records; the client's does not. To avoid
    false alarms we also compute an 'adjusted' figure that adds back an
    estimate for quarantined records (count x project-quarter average credits
    per eligible record). Materiality tolerance: 1% or 0.5 t, whichever is larger.
    """
    pj = d["projects"].set_index("project_id")
    g = f.groupby(["project_id", "quarter"])
    ours = g.agg(calculated_credits=("credits_base_t", "sum"),
                 n_eligible=("credit_eligible", lambda s: int(s.astype(bool).sum())),
                 n_quarantined=("credit_eligible", lambda s: int((~s.astype(bool)).sum()))).reset_index()
    ours["quarantine_addback"] = ours.calculated_credits / ours.n_eligible.replace(0, np.nan) * ours.n_quarantined
    ours["adjusted_credits"] = ours.calculated_credits + ours.quarantine_addback.fillna(0)
    ours["reporting_period"] = f"{YEAR}-" + ours.quarter
    reg = d["regulatory_reports"].merge(
        ours[["project_id", "reporting_period", "calculated_credits", "n_quarantined", "adjusted_credits"]],
        on=["project_id", "reporting_period"], how="outer")
    reg["variance_t"] = reg.client_estimated_credits - reg.calculated_credits
    reg["variance_pct"] = 100 * reg.variance_t / reg.calculated_credits.replace(0, np.nan)
    reg["adj_variance_pct"] = 100 * (reg.client_estimated_credits - reg.adjusted_credits) / reg.adjusted_credits.replace(0, np.nan)
    reg["reconciliation_status"] = np.select(
        [reg.client_estimated_credits.isna(),
         (reg.calculated_credits.abs() < 1e-9) & (reg.client_estimated_credits.abs() < 1e-9),
         reg.calculated_credits.abs() < 1e-9,
         (reg.variance_pct.abs() <= 1.0) | (reg.variance_t.abs() <= 0.5),
         (reg.adj_variance_pct.abs() <= 1.0) | ((reg.client_estimated_credits - reg.adjusted_credits).abs() <= 0.5)],
        ["Missing client report", "Zero credits - grid CI exceeds EER x CIref",
         "Client claims credits where none calculated", "Within tolerance",
         "Explained by quarantined records"], "Investigate")
    causes = []
    for r in reg.itertuples():
        cause = ""
        if r.reconciliation_status == "Investigate":
            ratio = r.client_estimated_credits / r.adjusted_credits
            cands = alt_factors(pj.loc[r.project_id], int(r.reporting_period[-1]), d)
            best = min(cands.items(), key=lambda kv: abs(kv[1] - ratio), default=None)
            if best and abs(best[1] - ratio) / best[1] < 0.01:
                cause = f"Likely: {best[0]} (expected ratio {best[1]:.3f}, observed {ratio:.3f})"
            else:
                cause = f"Unexplained (ratio {ratio:.3f}) - request client workpapers"
        causes.append(cause)
    reg["suspected_root_cause"] = causes
    return reg


# ----------------------------------------------------------------- forecast
def forecast(f, d) -> pd.DataFrame:
    pj = d["projects"].set_index("project_id")
    m = f[f.credit_eligible.astype(bool)].groupby(["project_id", "credit_pathway", "month"]) \
        .agg(quantity=("quantity", "sum"), credits_2025=("credits_base_t", "sum")).reset_index()
    out = []
    for r in m.itertuples():
        p = pj.loc[r.project_id]
        g = GROWTH_ASSUMPTION[p.project_type]
        qty26 = r.quantity * (1 + g)
        if r.credit_pathway.startswith("EV"):
            cr26 = CE.ev_credits(qty26, p.province, FORECAST_YEAR)
        elif r.credit_pathway == "RNG_S99":
            cr26 = CE.rng_vehicle_s99_credits(qty26, p.assumed_ci_gco2e_mj, FORECAST_YEAR)
        else:  # gaseous-class reference is flat; s.96 depends on ratio, scale with volume
            cr26 = r.credits_2025 * (1 + g)
        out.append(dict(project_id=r.project_id, credit_pathway=r.credit_pathway,
                        month=f"{FORECAST_YEAR}-{r.month[-2:]}", forecast_quantity=qty26,
                        forecast_credits_t=cr26, growth_assumption=g,
                        reference_ci_used=P.REFERENCE_CI_LIQUID[FORECAST_YEAR] if r.credit_pathway.startswith(("EV", "RNG_S99")) else P.REFERENCE_CI_GASEOUS))
    fc = pd.DataFrame(out)
    for s, price in P.PRICE_SCENARIOS.items():
        fc[f"revenue_{s.lower()}_cad"] = fc.forecast_credits_t * price
    return fc


# ----------------------------------------------------------------- reports
def regulatory_reports(f, rec, d):
    pj = d["projects"].set_index("project_id")
    cl = d["clients"].set_index("client_id")
    q = f.groupby(["project_id", "quarter", "credit_pathway", "quantity_unit"]).agg(
        quantity=("quantity", "sum"), energy_mj=("energy_mj", "sum"),
        weighted_ci=("ci_fuel_gco2e_mj", "mean"), credits_t=("credits_base_t", "sum"),
        quarantined_records=("credit_eligible", lambda s: int((~s.astype(bool)).sum()))).reset_index()
    q["client"] = q.project_id.map(pj.client_id).map(cl.client_name)
    q["province"] = q.project_id.map(pj.province)
    q["cfr_section"] = q.credit_pathway.map({"BIOGAS_S95": "s.95", "BIOGAS_S96": "s.96", "RNG_S95": "s.95",
                                             "RNG_S99": "s.99(3)", "EV_S101": "s.101", "EV_S102": "s.102"})
    q["registration_status"] = q.project_id.map(pj.registration_status)
    q["deadline"] = q.quarter.map(lambda x: "{2}-{0:02d}-{1:02d}".format(
        P.QUARTERLY_DEADLINES[x][0], P.QUARTERLY_DEADLINES[x][1], YEAR + P.QUARTERLY_DEADLINES[x][2]))
    q.insert(0, "label", "SIMULATED - ESTIMATE ONLY")
    (REPORTS / "quarterly").mkdir(parents=True, exist_ok=True)
    for qq, g in q.groupby("quarter"):
        g.round(2).to_csv(REPORTS / "quarterly" / f"quarterly_credit_creation_{YEAR}_{qq}.csv", index=False)
    a = q.groupby(["project_id", "client", "province", "credit_pathway", "cfr_section", "registration_status"]) \
        .agg(quantity=("quantity", "sum"), energy_mj=("energy_mj", "sum"), credits_t=("credits_t", "sum")) \
        .reset_index()
    for s, price in P.PRICE_SCENARIOS.items():
        a[f"value_{s.lower()}_cad"] = a.credits_t * price
    a.insert(0, "label", "SIMULATED - ESTIMATE ONLY")
    (REPORTS / "annual").mkdir(parents=True, exist_ok=True)
    a.round(2).to_csv(REPORTS / "annual" / f"annual_credit_creation_{YEAR}.csv", index=False)
    rec.round(2).to_csv(REPORTS / "annual" / f"client_estimate_reconciliation_{YEAR}.csv", index=False)
    return q, a


# ----------------------------------------------------------------- Power BI export
def export_powerbi(d, f, rec, fc):
    PBI.mkdir(parents=True, exist_ok=True)
    pj = d["projects"].copy()
    pj["client_name"] = pj.client_id.map(d["clients"].set_index("client_id").client_name)
    d["clients"].to_csv(PBI / "dim_client.csv", index=False)
    pj.to_csv(PBI / "dim_project.csv", index=False)
    d["ev_stations"].to_csv(PBI / "dim_station.csv", index=False)
    dates = pd.DataFrame({"date": pd.date_range("2025-01-01", "2026-12-31")})
    dates["year"], dates["quarter"] = dates.date.dt.year, "Q" + dates.date.dt.quarter.astype(str)
    dates["month_num"], dates["month_name"] = dates.date.dt.month, dates.date.dt.strftime("%b")
    dates["year_month"] = dates.date.dt.strftime("%Y-%m")
    dates.to_csv(PBI / "dim_date.csv", index=False, date_format="%Y-%m-%d")
    pd.DataFrame([dict(province=k, electricity_ci=v, s96_ci=min(v, 96)) for k, v in P.PROVINCIAL_ELECTRICITY_CI.items()]) \
        .to_csv(PBI / "dim_province.csv", index=False)
    pd.DataFrame([dict(scenario=k, price_cad=v, sort=i) for i, (k, v) in enumerate(P.PRICE_SCENARIOS.items())]) \
        .to_csv(PBI / "dim_price_scenario.csv", index=False)
    b = d["biogas_production"].rename(columns={"record_date": "date"})
    b.to_csv(PBI / "fact_biogas_daily.csv", index=False, date_format="%Y-%m-%d")
    r = d["rng_production"].rename(columns={"record_date": "date"})
    r.to_csv(PBI / "fact_rng_daily.csv", index=False, date_format="%Y-%m-%d")
    e = d["ev_charging_sessions"].copy()
    e["date"] = e.session_start.dt.normalize()
    e.to_csv(PBI / "fact_ev_sessions.csv", index=False, date_format="%Y-%m-%d %H:%M")
    f.rename(columns={"activity_date": "date"}).to_csv(PBI / "fact_credits.csv", index=False, date_format="%Y-%m-%d")
    rec.to_csv(PBI / "fact_regulatory_reports.csv", index=False)
    fc.assign(date=pd.to_datetime(fc.month + "-01")).to_csv(PBI / "fact_forecast_2026.csv", index=False,
                                                            date_format="%Y-%m-%d")
    iss = pd.read_csv(REPORTS / "data_quality" / "data_quality_issue_log.csv")
    iss.to_csv(PBI / "fact_dq_issues.csv", index=False)


def main():
    d = load()
    f = credits_fact(d)
    rec = reconcile(f, d)
    fc = forecast(f, d)
    q, a = regulatory_reports(f, rec, d)
    export_powerbi(d, f, rec, fc)
    f.to_csv(CLEAN / "credit_calculations.csv", index=False, date_format="%Y-%m-%d")
    fc.to_csv(CLEAN / "forecast_2026.csv", index=False)

    tot = a.groupby("registration_status").credits_t.sum()
    print("2025 estimated credits by status (t):\n", tot.round(0).to_string())
    print("\nBy pathway:\n", a.groupby("credit_pathway").credits_t.sum().round(0).to_string())
    print("\nEV EER scenario uplift (t):", round(f.credits_eer_scenario_t.sum() - f.credits_base_t.sum(), 0))
    print("\nReconciliation:\n", rec.reconciliation_status.value_counts().to_string())
    print(rec[rec.reconciliation_status != "Within tolerance"][
              ["project_id", "reporting_period", "client_estimated_credits", "calculated_credits",
               "variance_pct", "adj_variance_pct", "suspected_root_cause"]].round(2).to_string(index=False))
    print("\n2026 forecast credits (t):", round(fc.forecast_credits_t.sum()), "| base revenue $",
          f"{fc.revenue_base_cad.sum():,.0f}")


if __name__ == "__main__":
    main()
