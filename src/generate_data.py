"""
Generate the SIMULATED raw datasets for the project.

Operational records (production, charging sessions, client estimates) are
synthetic - no public per-project CFR data exists. Regulatory parameters,
provincial grid CIs, energy densities, deadlines and market prices are REAL
values from SOR/2022-140 and ECCC publications (see cfr_params.py).

Data-quality defects are injected on purpose so the cleaning pipeline has
something real to find. A defect ledger is written to data/raw/_injected_defects.csv
so the validation step can be scored against ground truth.

Run:  python src/generate_data.py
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
RAW = ROOT / "data" / "raw"
REF = ROOT / "data" / "reference"
RNG_SEED = 2025
rng = np.random.default_rng(RNG_SEED)

YEAR = 2025
DAYS = pd.date_range(f"{YEAR}-01-01", f"{YEAR}-12-31", freq="D")
DEFECTS: list[dict] = []


def log_defect(table, record_id, column, defect_type, detail=""):
    DEFECTS.append(dict(table=table, record_id=record_id, column=column,
                        defect_type=defect_type, detail=detail))


# =========================================================================
# 1. Clients and projects (fictional names, real provinces)
# =========================================================================
CLIENTS = pd.DataFrame([
    ("C01", "Northfield Agri-Energy Ltd. (SIMULATED)", "ON", "Agriculture"),
    ("C02", "Prairie Bovine Renewables Inc. (SIMULATED)", "AB", "Agriculture"),
    ("C03", "Laurentian Organics Recovery (SIMULATED)", "QC", "Waste management"),
    ("C04", "Saskatoon Hog & Power Co-op (SIMULATED)", "SK", "Agriculture"),
    ("C05", "Atlantic Water Utilities Corp. (SIMULATED)", "NS", "Municipal utility"),
    ("C06", "Red River Foods Processing (SIMULATED)", "MB", "Food processing"),
    ("C07", "Coastal Landfill Gas Partners (SIMULATED)", "BC", "Waste management"),
    ("C08", "GreenRoute Logistics (SIMULATED)", "ON", "Transportation"),
    ("C09", "VoltWay Charging Network (SIMULATED)", "ON", "EV charging"),
    ("C10", "TransCanada Plug Fleet Services (SIMULATED)", "BC", "EV charging"),
], columns=["client_id", "client_name", "hq_province", "sector"])

# pathway codes map to the regulatory section used for credits
PROJECTS = pd.DataFrame([
    # id,  client, type,    prov, pathway,      description,                         assumed CI, scale, facility, reg_status,   eligible
    ("P01", "C01", "Biogas", "ON", "BIOGAS_S95", "Dairy manure digester - boiler fuel", 22.0, 1.0, "FAC-ON-01", "Registered", "Yes"),
    ("P02", "C02", "Biogas", "AB", "BIOGAS_S96", "Feedlot manure digester - CHP", 18.0, 1.6, "FAC-AB-02", "Registered", "Yes"),
    ("P03", "C03", "Biogas", "QC", "BIOGAS_S95", "Food-waste digester - process heat", 15.0, 1.3, "FAC-QC-03", "Registered", "Yes"),
    ("P04", "C04", "Biogas", "SK", "BIOGAS_S96", "Hog manure digester - CHP", 20.0, 0.9, "FAC-SK-04", "Registered", "Yes"),
    ("P05", "C05", "Biogas", "NS", "BIOGAS_S96", "Wastewater sludge digester - CHP", 25.0, 0.8, "FAC-NS-05", "Registered", "Yes"),
    ("P06", "C06", "Biogas", "MB", "BIOGAS_S95", "Potato wastewater digester - boiler", 24.0, 0.7, "FAC-MB-06", "Pending registration", "Under review"),
    ("P07", "C01", "RNG", "ON", "RNG_S95", "Landfill gas upgrading - pipeline", 38.0, 1.5, "FAC-ON-07", "Registered", "Yes"),
    ("P08", "C07", "RNG", "BC", "RNG_S95", "Landfill gas upgrading - pipeline", 35.0, 1.8, "FAC-BC-08", "Registered", "Yes"),
    ("P09", "C03", "RNG", "QC", "RNG_S95", "Food-waste biogas upgrading - pipeline", 12.0, 0.6, "FAC-QC-03", "Registered", "Yes"),
    ("P10", "C02", "RNG", "AB", "RNG_S99", "Dairy RNG - CNG trucks via pipeline contract", 10.0, 0.7, "FAC-AB-10", "Registered", "Yes"),
    ("P11", "C08", "RNG", "ON", "RNG_S99", "RNG to CNG fleet station", 30.0, 0.9, "FAC-ON-11", "Registered", "Yes"),
    ("P12", "C05", "RNG", "NB", "RNG_S95", "Landfill gas upgrading - pipeline", 40.0, 0.8, "FAC-NB-12", "Registered", "Yes"),
    ("P13", "C09", "EV", "ON", "EV_S102", "Public DCFC network - Toronto", None, 1.0, None, "Registered", "Yes"),
    ("P14", "C09", "EV", "QC", "EV_S102", "Public L2/DCFC network - Montreal", None, 1.0, None, "Registered", "Yes"),
    ("P15", "C07", "EV", "BC", "EV_S102", "Public network - Vancouver", None, 0.9, None, "Registered", "Yes"),
    ("P16", "C04", "EV", "AB", "EV_S101", "Transit e-bus depot - Calgary", None, 1.0, None, "Registered", "Yes"),
    ("P17", "C08", "EV", "ON", "EV_S101", "Delivery van fleet depot - Mississauga", None, 1.0, None, "Registered", "Yes"),
    ("P18", "C10", "EV", "NS", "EV_S102", "Public network - Halifax", None, 0.6, None, "Registered", "Yes"),
    ("P19", "C06", "EV", "MB", "EV_S101", "Workplace L2 chargers - Winnipeg", None, 0.4, None, "Registered", "Yes"),
    ("P20", "C10", "EV", "SK", "EV_S101", "Fleet depot - Regina", None, 0.5, None, "Pending registration", "Under review"),
], columns=["project_id", "client_id", "project_type", "province", "pathway", "description",
            "assumed_ci_gco2e_mj", "scale", "facility_id", "registration_status", "eligibility"])

PROJECTS["cfr_section"] = PROJECTS["pathway"].map({
    "BIOGAS_S95": "s.95 gaseous class", "BIOGAS_S96": "s.96 biogas to electricity",
    "RNG_S95": "s.95 gaseous class", "RNG_S99": "s.99(3) RNG to vehicles",
    "EV_S101": "s.101 charging-site host", "EV_S102": "s.102 charging-network operator"})
PROJECTS["compliance_category"] = PROJECTS["pathway"].map(
    lambda p: "CC3 - fuel/energy for vehicles" if p in ("RNG_S99", "EV_S101", "EV_S102")
    else "CC2 - low-CI fuel supply (gaseous class)")
PROJECTS["verification_status"] = ["Verified", "Verified", "In progress", "Verified", "Not started",
                                   "Not started", "Verified", "Verified", "In progress", "Verified",
                                   "In progress", "Verified", "Verified", "Verified", "In progress",
                                   "Verified", "Verified", "Not started", "Verified", "Not started"]
PROJECTS["ci_basis"] = np.where(PROJECTS["project_type"] == "EV",
                                "Schedule 6 s.9 provincial grid CI",
                                "ASSUMPTION - project CI pending s.85 approval")
PROJECTS["registration_date"] = np.where(PROJECTS["registration_status"] == "Registered",
                                         "2024-0" + pd.Series(rng.integers(1, 10, 20)).astype(str) + "-15", "")

# =========================================================================
# 2. Biogas daily operations
# =========================================================================
FEEDSTOCK = {
    "P01": ("Dairy manure", 180, 24), "P02": ("Beef feedlot manure", 260, 30),
    "P03": ("Source-separated food waste", 95, 115), "P04": ("Hog manure", 210, 20),
    "P05": ("Wastewater sludge", 300, 14), "P06": ("Potato processing wastewater", 400, 9),
}  # (type, base tonnes/day, m3 biogas per tonne)

bio_rows = []
for _, pr in PROJECTS[PROJECTS.project_type == "Biogas"].iterrows():
    ftype, tpd, yld = FEEDSTOCK[pr.project_id]
    for d in DAYS:
        season = 1 + 0.08 * np.cos(2 * np.pi * (d.dayofyear - 200) / 365)  # peak late July: warmer digesters yield more gas
        tonnes = max(0, rng.normal(tpd * pr.scale, tpd * pr.scale * 0.06))
        biogas = tonnes * yld * season * rng.normal(1, 0.04)
        ch4 = np.clip(rng.normal(58 if "manure" in ftype.lower() else 62, 2.0), 50, 70)
        energy_in_mj = biogas * ch4 / 100 * 35.8  # measured LHV basis
        is_chp = pr.pathway == "BIOGAS_S96"
        elec_gen_kwh = energy_in_mj * rng.normal(0.37, 0.01) / 3.6 if is_chp else 0.0
        heat_used_mj = energy_in_mj * (rng.normal(0.40, 0.03) if is_chp else rng.normal(0.78, 0.03))
        parasitic_kwh = biogas * rng.normal(0.11, 0.01)
        leak_m3 = biogas * ch4 / 100 * rng.uniform(0.005, 0.02)
        # P03 sends part of its biogas to the P09 upgrader (shared facility)
        to_upgrader = biogas * 0.45 if pr.project_id == "P03" else 0.0
        bio_rows.append(dict(
            project_id=pr.project_id, facility_id=pr.facility_id, record_date=d.strftime("%Y-%m-%d"),
            feedstock_type=ftype, feedstock_tonnes=round(tonnes, 2), biogas_m3=round(biogas, 1),
            volume_unit="m3", methane_pct=round(ch4, 2), electricity_consumed_kwh=round(parasitic_kwh, 1),
            electricity_generated_kwh=round(elec_gen_kwh, 1), heat_used_mj=round(heat_used_mj, 0),
            methane_leakage_m3=round(leak_m3, 2), biogas_to_upgrader_m3=round(to_upgrader, 1),
            end_use="CHP electricity" if is_chp else "Thermal (boiler/process heat)"))
biogas = pd.DataFrame(bio_rows)
biogas.insert(0, "record_id", [f"BG{i:05d}" for i in range(1, len(biogas) + 1)])

# =========================================================================
# 3. RNG daily operations
# =========================================================================
RNG_BASE = {"P07": 52000, "P08": 61000, "P10": 21000, "P11": 30000, "P12": 26000}  # raw biogas m3/day
rng_rows = []
p03_upgrader = biogas[biogas.project_id == "P03"].set_index("record_date")["biogas_to_upgrader_m3"]
for _, pr in PROJECTS[PROJECTS.project_type == "RNG"].iterrows():
    for d in DAYS:
        ds = d.strftime("%Y-%m-%d")
        if pr.project_id == "P09":
            raw_in = float(p03_upgrader[ds])
            ch4_raw = 62.0
        else:
            raw_in = max(0, rng.normal(RNG_BASE[pr.project_id], RNG_BASE[pr.project_id] * 0.05))
            ch4_raw = rng.normal(50 if pr.pathway == "RNG_S95" else 58, 1.5)
        downtime = rng.random() < 0.015
        recovery = 0 if downtime else rng.normal(0.965, 0.008)
        purity = np.clip(rng.normal(97.6, 0.5), 95.5, 99.2)
        rng_m3 = raw_in * ch4_raw / 100 * recovery / (purity / 100)
        energy_mj = rng_m3 * P.ENERGY_DENSITY["rng_MJ_per_m3"]
        inject = rng_m3 * rng.uniform(0.985, 1.0)
        vehicle = inject * rng.uniform(0.55, 0.75) if pr.pathway == "RNG_S99" else 0.0
        transport_fuel_l = raw_in * 0.0009 + rng.normal(15, 3)  # trucks hauling feedstock
        cost = 8.5 * rng_m3 / 26.3 + rng.normal(1800, 150)  # ~$/GJ-ish structure + fixed
        rng_rows.append(dict(
            project_id=pr.project_id, facility_id=pr.facility_id, record_date=ds,
            raw_biogas_input_m3=round(raw_in, 1), rng_produced_m3=round(rng_m3, 1),
            methane_purity_pct=round(purity, 2), energy_content_mj=round(energy_mj, 0),
            pipeline_injection_m3=round(inject, 1), vehicle_fuel_dispensed_m3=round(vehicle, 1),
            transport_diesel_l=round(max(transport_fuel_l, 0), 1),
            electricity_consumed_kwh=round(raw_in * rng.normal(0.27, 0.02), 1),
            production_cost_cad=round(max(cost, 0), 2)))
rngdf = pd.DataFrame(rng_rows)
rngdf.insert(0, "record_id", [f"RN{i:05d}" for i in range(1, len(rngdf) + 1)])

# =========================================================================
# 4. EV charging stations and sessions
# =========================================================================
CITY = {"P13": ("Toronto", 43.6532, -79.3832), "P14": ("Montreal", 45.5019, -73.5674),
        "P15": ("Vancouver", 49.2827, -123.1207), "P16": ("Calgary", 51.0447, -114.0719),
        "P17": ("Mississauga", 43.5890, -79.6441), "P18": ("Halifax", 44.6488, -63.5752),
        "P19": ("Winnipeg", 49.8951, -97.1384), "P20": ("Regina", 50.4452, -104.6189)}
EV_PROFILE = {  # n_stations, sessions_total, charger mix, vehicle mix, price
    "P13": (14, 3600, {"DCFC": 0.8, "L2": 0.2}, {"BEV passenger": 0.85, "PHEV passenger": 0.10, "Ride-hail BEV": 0.05}, 0.49),
    "P14": (16, 3300, {"DCFC": 0.4, "L2": 0.6}, {"BEV passenger": 0.80, "PHEV passenger": 0.20}, 0.30),
    "P15": (12, 2600, {"DCFC": 0.6, "L2": 0.4}, {"BEV passenger": 0.88, "PHEV passenger": 0.12}, 0.42),
    "P16": (8, 1500, {"Depot DCFC": 1.0}, {"Transit e-bus": 1.0}, 0.0),
    "P17": (10, 2200, {"L2": 0.7, "Depot DCFC": 0.3}, {"Delivery e-van": 1.0}, 0.0),
    "P18": (6, 900, {"DCFC": 0.7, "L2": 0.3}, {"BEV passenger": 0.9, "PHEV passenger": 0.1}, 0.45),
    "P19": (5, 650, {"L2": 1.0}, {"BEV passenger": 0.7, "PHEV passenger": 0.3}, 0.15),
    "P20": (4, 600, {"Depot DCFC": 1.0}, {"Light-duty fleet truck": 1.0}, 0.0),
}
POWER = {"L2": (7.2, 0.85), "DCFC": (100, 0.65), "Depot DCFC": (150, 0.75)}

stations, sessions = [], []
sid = 0
for pid, (n_st, n_sess, cmix, vmix, price) in EV_PROFILE.items():
    city, lat, lon = CITY[pid]
    prov = PROJECTS.set_index("project_id").loc[pid, "province"]
    st_ids = []
    for k in range(n_st):
        ctype = rng.choice(list(cmix), p=list(cmix.values()))
        st = f"{pid}-ST{k + 1:02d}"
        st_ids.append((st, ctype))
        stations.append(dict(station_id=st, project_id=pid, city=city, province=prov,
                             latitude=round(lat + rng.normal(0, 0.03), 5),
                             longitude=round(lon + rng.normal(0, 0.04), 5),
                             charger_type=ctype, rated_kw=POWER[ctype][0],
                             public_access="Yes" if pid in ("P13", "P14", "P15", "P18") else "No",
                             commissioned=f"202{rng.integers(2, 5)}-0{rng.integers(1, 10)}-01"))
    # seasonal session dates: more in summer for public, flat for depots
    w = np.array([1 + 0.15 * np.sin(2 * np.pi * (d.dayofyear - 100) / 365) for d in DAYS])
    dates = rng.choice(DAYS, size=n_sess, p=w / w.sum())
    for d in dates:
        st, ctype = st_ids[rng.integers(len(st_ids))]
        vt = rng.choice(list(vmix), p=list(vmix.values()))
        kw, util = POWER[ctype]
        winter = 1.12 if pd.Timestamp(d).month in (12, 1, 2) else 1.0
        if ctype == "L2":
            dur = rng.uniform(60, 420)
        elif ctype == "DCFC":
            dur = rng.uniform(15, 55)
        else:
            dur = rng.uniform(90, 300)
        kwh = kw * util * dur / 60 * rng.normal(1, 0.08) * winter
        if vt == "PHEV passenger":
            kwh = min(kwh, rng.uniform(8, 16))
        kwh = min(kwh, kw * dur / 60 * 0.97)  # cannot exceed charger rating
        start = pd.Timestamp(d) + pd.Timedelta(minutes=int(rng.integers(0, 1440 - int(dur) - 1)))
        end = start + pd.Timedelta(minutes=int(dur))
        rev = kwh * price if ctype != "L2" else (dur / 60) * (2.0 if price else 0)
        sessions.append(dict(project_id=pid, station_id=st, vehicle_type=vt,
                             session_start=start.strftime("%Y-%m-%d %H:%M"),
                             session_end=end.strftime("%Y-%m-%d %H:%M"),
                             duration_min=round(dur, 1), energy_delivered=round(kwh, 3), energy_unit="kWh",
                             grid_ci_gco2e_mj=P.PROVINCIAL_ELECTRICITY_CI[prov],
                             charging_revenue_cad=round(rev, 2)))
stations = pd.DataFrame(stations)
ev = pd.DataFrame(sessions).sort_values("session_start").reset_index(drop=True)
ev.insert(0, "session_id", [f"EV{i:05d}" for i in range(1, len(ev) + 1)])

# =========================================================================
# 5. Carbon market reference table (REAL values)
# =========================================================================
market = pd.DataFrame([dict(
    compliance_year=y, reference_ci_liquid=P.REFERENCE_CI_LIQUID[y],
    reference_ci_gaseous=P.REFERENCE_CI_GASEOUS, default_ci_schedule6=P.DEFAULT_CI_SCHEDULE6[y],
    eer_statutory_electricity=P.EER_STATUTORY_ELECTRICITY,
    observed_avg_credit_price_cad={2022: 133.00, 2023: 133.00, 2024: 157.07, 2025: 142.19}.get(y),
    price_note={2022: "ECCC 2022-23 combined average", 2023: "ECCC 2022-23 combined average",
                2024: "ECCC 2024 compliance-year average", 2025: "ECCC Q2 2025 quarterly average"}.get(y, "No observed price - use scenarios"),
    source="SOR/2022-140 Sch.1, Sch.6; ECCC credit market reports") for y in range(2022, 2031)])
grid = pd.DataFrame([dict(province=k, electricity_ci_gco2e_mj=v,
                          s96_ci_used=min(v, P.S96_PROVINCIAL_CI_CAP),
                          ev_t_per_mwh_2025_eer_2_5=round(CE.credit_factor_ev_t_per_mwh(k, 2025), 4),
                          ev_t_per_mwh_2025_eer_3_4_scenario=round(CE.credit_factor_ev_t_per_mwh(k, 2025, 3.4), 4),
                          source="SOR/2022-140 Schedule 6 s.9")
                     for k, v in P.PROVINCIAL_ELECTRICITY_CI.items()])
price_scen = pd.DataFrame([dict(scenario=k, price_cad_per_credit=v) for k, v in P.PRICE_SCENARIOS.items()])

# =========================================================================
# 6. Regulatory submissions (client-prepared estimates, with errors)
# =========================================================================
def true_quarter_credits() -> pd.DataFrame:
    """Quick 'true' credits on clean generated data for building client estimates."""
    out = []
    pj = PROJECTS.set_index("project_id")
    b = biogas.copy(); b["q"] = pd.to_datetime(b.record_date).dt.quarter
    for (pid, q), g in b.groupby(["project_id", "q"]):
        ci = pj.loc[pid, "assumed_ci_gco2e_mj"]
        if pj.loc[pid, "pathway"] == "BIOGAS_S95":
            qty = (g.biogas_m3 - g.biogas_to_upgrader_m3).sum()
            cr = CE.biogas_s95_credits(qty, ci)
        else:
            e = g.electricity_generated_kwh.sum() * 3.6
            cr = CE.biogas_s96_credits(g.biogas_m3.sum(), ci, e, e, pj.loc[pid, "province"])
        out.append((pid, q, cr))
    r = rngdf.copy(); r["q"] = pd.to_datetime(r.record_date).dt.quarter
    for (pid, q), g in r.groupby(["project_id", "q"]):
        ci = pj.loc[pid, "assumed_ci_gco2e_mj"]
        veh = g.vehicle_fuel_dispensed_m3.sum()
        cr = CE.rng_vehicle_s99_credits(veh, ci, YEAR) + CE.rng_s95_credits(g.pipeline_injection_m3.sum() - veh, ci)
        out.append((pid, q, cr))
    e = ev.copy(); e["q"] = pd.to_datetime(e.session_start).dt.quarter
    for (pid, q), g in e.groupby(["project_id", "q"]):
        out.append((pid, q, CE.ev_credits(g.energy_delivered.sum(), pj.loc[pid, "province"], YEAR)))
    return pd.DataFrame(out, columns=["project_id", "quarter", "credits"])


tq = true_quarter_credits()


def p02_factor():
    """Ratio produced by using AB grid CI 218 instead of the s.96(4) cap of 96."""
    g = biogas[(biogas.project_id == "P02") & (pd.to_datetime(biogas.record_date).dt.quarter == 2)]
    e = g.electricity_generated_kwh.sum() * 3.6
    ci_e = CE.biogas_electricity_ci(18.0, g.biogas_m3.sum(), e)
    return (218 - ci_e) / (96 - ci_e)

reg_rows = []
ERRORS = {  # deliberate client-side calculation mistakes (ground truth for discrepancy tests)
    ("P13", 2): ("Used 2024 reference CI (87.9) instead of 2025 (86.6)", None),
    ("P07", 3): ("Applied liquid-class reference CI to pipeline RNG", None),
    ("P03", 1): ("Double counted biogas sent to RNG upgrader (s.95(2))", None),
    ("P17", 4): ("Used EER 3.4 without documented Specifications election", None),
    ("P02", 2): ("Used Alberta grid CI 218 without s.96(4) 96 g/MJ cap", None),
    ("P14", 3): ("Transposition error in kWh total", None),
}
for _, row in tq.iterrows():
    pid, q, cr = row.project_id, int(row.quarter), row.credits
    pr = PROJECTS.set_index("project_id").loc[pid]
    est = cr * rng.normal(1.0, 0.003)  # rounding / meter-timing noise
    if (pid, q) in ERRORS:
        log_defect("regulatory_reports", f"{pid} {YEAR}-Q{q}", "client_estimated_credits",
                   "client_calculation_error", ERRORS[(pid, q)][0])
        factor = {("P13", 2): (2.5 * 87.9 - 14) / (2.5 * 86.6 - 14),
                  ("P07", 3): (86.6 - 38) / (67.8 - 38),
                  ("P03", 1): 1 / 0.55,
                  ("P17", 4): (3.4 * 86.6 - 14) / (2.5 * 86.6 - 14),
                  ("P02", 2): p02_factor(),
                  ("P14", 3): 1.09}[(pid, q)]
        est = cr * factor
    m, dday, yoff = P.QUARTERLY_DEADLINES[f"Q{q}"]
    deadline = pd.Timestamp(YEAR + yoff, m, dday)
    status = pr.verification_status
    if deadline > pd.Timestamp("2026-11-26"):
        submitted = ""
    else:
        submitted = (deadline - pd.Timedelta(days=int(rng.integers(-12, 25)))).strftime("%Y-%m-%d")
    docs = rng.choice(["Complete", "Complete", "Complete", "Missing meter calibration cert",
                       "Missing feedstock delivery tickets", "Missing CI approval letter"])
    reg_rows.append(dict(project_id=pid, compliance_year=YEAR, reporting_period=f"{YEAR}-Q{q}",
                         client_estimated_credits=round(est, 2), submission_deadline=deadline.strftime("%Y-%m-%d"),
                         submitted_date=submitted, verification_status=status,
                         supporting_documentation=docs))
reg = pd.DataFrame(reg_rows)
reg.insert(0, "report_id", [f"RR{i:03d}" for i in range(1, len(reg) + 1)])
# remove one submission entirely (missing record) for the DQ dashboard
missing_rep = reg[(reg.project_id == "P18") & (reg.reporting_period == "2025-Q3")].index
log_defect("regulatory_reports", "P18 2025-Q3", "*", "missing_record", "Quarterly report row absent")
reg = reg.drop(missing_rep).reset_index(drop=True)


# =========================================================================
# 7. Inject data-quality defects
# =========================================================================
def inject(df: pd.DataFrame, table: str, id_col: str, date_col: str,
           num_cols: list[str], neg_cols: list[str], out_cols: list[str]) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    df[date_col] = df[date_col].astype(object)
    # missing values ~1.2% of rows in a random numeric column
    for i in rng.choice(n, int(n * 0.012), replace=False):
        c = rng.choice(num_cols)
        df.at[i, c] = np.nan
        log_defect(table, df.at[i, id_col], c, "missing_value")
    # invalid dates ~0.4%
    bad_dates = ["2025-02-30", "2025-13-05", "31/12/2025", "2026-07-01", "N/A", ""]
    for i in rng.choice(n, int(n * 0.004), replace=False):
        b = rng.choice(bad_dates)
        df.at[i, date_col] = b if date_col != "session_start" else (b + " 10:00" if b else "")
        log_defect(table, df.at[i, id_col], date_col, "invalid_date", b or "blank")
    # negative consumption values ~0.3%
    for i in rng.choice(n, max(3, int(n * 0.003)), replace=False):
        c = rng.choice(neg_cols)
        if pd.notna(df.at[i, c]) and df.at[i, c] > 0:
            df.at[i, c] = -df.at[i, c]
            log_defect(table, df.at[i, id_col], c, "negative_value")
    # outliers ~0.3% (x 8-12)
    for i in rng.choice(n, max(3, int(n * 0.003)), replace=False):
        c = rng.choice(out_cols)
        if pd.notna(df.at[i, c]) and df.at[i, c] > 0:
            df.at[i, c] = round(df.at[i, c] * rng.uniform(8, 12), 2)
            log_defect(table, df.at[i, id_col], c, "outlier")
    # exact duplicates ~1%
    dup_idx = rng.choice(n, int(n * 0.01), replace=False)
    dups = df.iloc[dup_idx]
    for rid in dups[id_col]:
        log_defect(table, rid, "*", "duplicate_record")
    df = pd.concat([df, dups]).sample(frac=1, random_state=RNG_SEED).reset_index(drop=True)
    return df


biogas_raw = inject(biogas, "biogas_production", "record_id", "record_date",
                    ["biogas_m3", "methane_pct", "feedstock_tonnes", "electricity_consumed_kwh"],
                    ["electricity_consumed_kwh", "feedstock_tonnes"], ["biogas_m3", "feedstock_tonnes"])
# incorrect units: biogas recorded in ft3
for i in rng.choice(len(biogas_raw), 18, replace=False):
    if pd.notna(biogas_raw.at[i, "biogas_m3"]) and biogas_raw.at[i, "biogas_m3"] > 0:
        biogas_raw.at[i, "biogas_m3"] = round(biogas_raw.at[i, "biogas_m3"] * 35.3147, 1)
        biogas_raw.at[i, "volume_unit"] = "ft3"
        log_defect("biogas_production", biogas_raw.at[i, "record_id"], "biogas_m3", "incorrect_unit", "ft3")

rng_raw = inject(rngdf, "rng_production", "record_id", "record_date",
                 ["rng_produced_m3", "methane_purity_pct", "pipeline_injection_m3", "production_cost_cad"],
                 ["electricity_consumed_kwh", "transport_diesel_l"], ["rng_produced_m3", "production_cost_cad"])
# calculation discrepancies: energy_content_mj inconsistent with rng x 38
for i in rng.choice(len(rng_raw), 25, replace=False):
    if pd.notna(rng_raw.at[i, "energy_content_mj"]) and rng_raw.at[i, "energy_content_mj"] > 0:
        rng_raw.at[i, "energy_content_mj"] = round(rng_raw.at[i, "energy_content_mj"] * rng.choice([0.0353, 1.18, 0.82]), 0)
        log_defect("rng_production", rng_raw.at[i, "record_id"], "energy_content_mj", "calculation_discrepancy")
# injection > production (double-claim risk)
for i in rng.choice(len(rng_raw), 10, replace=False):
    if pd.notna(rng_raw.at[i, "rng_produced_m3"]) and rng_raw.at[i, "rng_produced_m3"] > 0:
        rng_raw.at[i, "pipeline_injection_m3"] = round(rng_raw.at[i, "rng_produced_m3"] * 1.25, 1)
        log_defect("rng_production", rng_raw.at[i, "record_id"], "pipeline_injection_m3", "injection_exceeds_production")

ev_raw = inject(ev, "ev_charging_sessions", "session_id", "session_start",
                ["energy_delivered", "duration_min", "charging_revenue_cad"],
                ["energy_delivered", "duration_min"], ["energy_delivered"])
# incorrect units: Wh labelled correctly, and Wh mislabelled as kWh
for j, i in enumerate(rng.choice(len(ev_raw), 60, replace=False)):
    if pd.notna(ev_raw.at[i, "energy_delivered"]) and ev_raw.at[i, "energy_delivered"] > 0:
        ev_raw.at[i, "energy_delivered"] = round(ev_raw.at[i, "energy_delivered"] * 1000, 1)
        if j % 2 == 0:
            ev_raw.at[i, "energy_unit"] = "Wh"
        log_defect("ev_charging_sessions", ev_raw.at[i, "session_id"], "energy_delivered", "incorrect_unit",
                   "Wh labelled" if j % 2 == 0 else "Wh mislabelled as kWh")

# =========================================================================
# 8. Write files
# =========================================================================
RAW.mkdir(parents=True, exist_ok=True); REF.mkdir(parents=True, exist_ok=True)
CLIENTS.to_csv(RAW / "clients.csv", index=False)
PROJECTS.drop(columns=["scale"]).to_csv(RAW / "projects.csv", index=False)
biogas_raw.to_csv(RAW / "biogas_production.csv", index=False)
rng_raw.to_csv(RAW / "rng_production.csv", index=False)
stations.to_csv(RAW / "ev_stations.csv", index=False)
ev_raw.to_csv(RAW / "ev_charging_sessions.csv", index=False)
reg.to_csv(RAW / "regulatory_reports.csv", index=False)
market.to_csv(REF / "cfr_reference_parameters.csv", index=False)
grid.to_csv(REF / "provincial_electricity_ci.csv", index=False)
price_scen.to_csv(REF / "credit_price_scenarios.csv", index=False)
pd.DataFrame(DEFECTS).to_csv(RAW / "_injected_defects.csv", index=False)

total = len(biogas_raw) + len(rng_raw) + len(ev_raw) + len(reg) + len(stations) + len(PROJECTS) + len(CLIENTS)
print(f"biogas {len(biogas_raw):,} | rng {len(rng_raw):,} | ev sessions {len(ev_raw):,} | "
      f"stations {len(stations)} | reg reports {len(reg)} | TOTAL {total:,}")
print(f"defects injected: {len(DEFECTS):,}")
print(pd.DataFrame(DEFECTS).defect_type.value_counts().to_string())
