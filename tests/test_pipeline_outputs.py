"""
Integration tests on the cleaned data and calculated outputs.
Run the pipeline first:  python src/run_pipeline.py
"""
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
C, DQ, A = ROOT / "data/cleaned", ROOT / "reports/data_quality", ROOT / "reports/annual"


@pytest.fixture(scope="module")
def data():
    return {n: pd.read_csv(C / f"{n}.csv") for n in
            ["biogas_production", "rng_production", "ev_charging_sessions", "credit_calculations",
             "regulatory_reports"]}


def test_no_duplicate_ids(data):
    assert data["biogas_production"].record_id.is_unique
    assert data["rng_production"].record_id.is_unique
    assert data["ev_charging_sessions"].session_id.is_unique


def test_units_standardised(data):
    assert set(data["biogas_production"].volume_unit) == {"m3"}
    assert set(data["ev_charging_sessions"].energy_unit) == {"kWh"}


def test_credit_eligible_records_are_clean(data):
    for t, qty in [("biogas_production", "biogas_m3"), ("rng_production", "rng_produced_m3"),
                   ("ev_charging_sessions", "energy_delivered")]:
        df = data[t]
        ok = df[df.credit_eligible]
        assert (ok[qty] >= 0).all(), t
        assert ok[qty].notna().all(), t


def test_ev_power_physically_possible(data):
    ev = data["ev_charging_sessions"]
    st = pd.read_csv(C / "ev_stations.csv")[["station_id", "rated_kw"]]
    ev = ev[ev.credit_eligible].merge(st, on="station_id")
    implied = ev.energy_delivered / (ev.duration_min / 60)
    assert (implied <= ev.rated_kw * 1.1).all()


def test_no_double_counting_biogas_to_upgrader(data):
    b = data["biogas_production"]
    b = b[b.credit_eligible]
    lhs = b.biogas_creditable_m3 + b.biogas_to_upgrader_m3
    assert ((lhs - b.biogas_m3).abs() < 0.2).all()


def test_rng_split_never_exceeds_injection(data):
    r = data["rng_production"]
    r = r[r.credit_eligible]
    assert (r.vehicle_fuel_dispensed_m3 <= r.pipeline_injection_m3 * 1.01 + 1e-6).all()
    assert (r.pipeline_injection_m3 <= r.rng_produced_m3 * 1.01 + 1e-6).all()


def test_quarantined_records_earn_no_credits(data):
    f = data["credit_calculations"]
    assert f.loc[~f.credit_eligible, "credits_base_t"].sum() == 0


def test_detection_recall_is_complete():
    s = pd.read_csv(DQ / "detection_recall_vs_injected.csv")
    assert (s.recall_pct == 100).all(), s


def test_reconciliation_flags_injected_client_errors():
    rec = pd.read_csv(A / "client_estimate_reconciliation_2025.csv")
    flagged = set(zip(rec.loc[rec.reconciliation_status == "Investigate", "project_id"],
                      rec.loc[rec.reconciliation_status == "Investigate", "reporting_period"]))
    material = {("P02", "2025-Q2"), ("P03", "2025-Q1"), ("P07", "2025-Q3"),
                ("P14", "2025-Q3"), ("P17", "2025-Q4")}
    assert material <= flagged
    assert ("P18", "2025-Q3") in set(zip(rec.loc[rec.reconciliation_status == "Missing client report", "project_id"],
                                         rec.loc[rec.reconciliation_status == "Missing client report", "reporting_period"]))
