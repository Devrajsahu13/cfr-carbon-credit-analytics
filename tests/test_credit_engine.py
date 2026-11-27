"""
Calculation test cases. Expected values were worked by hand from the formulas
in SOR/2022-140 (see docs/calculation_test_cases.md for the arithmetic).
Run:  pytest -q
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cfr_params as P  # noqa: E402
import credit_engine as CE  # noqa: E402


# ---------------------------------------------------------- regulatory constants
def test_schedule1_reference_ci():
    assert P.REFERENCE_CI_LIQUID[2025] == 86.6
    assert P.REFERENCE_CI_LIQUID[2030] == 80.1
    assert P.REFERENCE_CI_GASEOUS == 67.8
    # liquid reference declines 1.3 g/MJ per year from 2024
    for y in range(2024, 2030):
        assert P.REFERENCE_CI_LIQUID[y] - P.REFERENCE_CI_LIQUID[y + 1] == pytest.approx(1.3)


def test_schedule2_energy_density():
    assert P.ENERGY_DENSITY["biogas_MJ_per_m3"] == 18.57
    assert P.ENERGY_DENSITY["rng_MJ_per_m3"] == 38.0
    assert P.ENERGY_DENSITY["electricity_MJ_per_kWh"] == 3.6


def test_schedule6_grid_ci():
    assert P.PROVINCIAL_ELECTRICITY_CI["ON"] == 14
    assert P.PROVINCIAL_ELECTRICITY_CI["QC"] == 5
    assert P.PROVINCIAL_ELECTRICITY_CI["AB"] == 218


# ---------------------------------------------------------- TC-01..04 EV (s.101/102)
def test_tc01_ev_ontario_1mwh():
    # (2.5 x 86.6 - 14) x (1000 x 3.6) x 1e-6 = 202.5 x 0.0036
    assert CE.ev_credits(1000, "ON", 2025) == pytest.approx(0.729)


def test_tc02_ev_alberta_statutory_eer_is_zero():
    # 2.5 x 86.6 = 216.5 < 218 -> CIdiff negative -> no credits
    assert CE.ev_credits(1000, "AB", 2025) == 0.0


def test_tc03_ev_alberta_specifications_eer_scenario():
    # (3.4 x 86.6 - 218) x 0.0036 = 76.44 x 0.0036
    assert CE.ev_credits(1000, "AB", 2025, eer=3.4) == pytest.approx(0.275184)


def test_tc04_ev_reference_ci_declines_2026():
    # (2.5 x 85.3 - 14) x 0.0036 = 199.25 x 0.0036
    assert CE.ev_credits(1000, "ON", 2026) == pytest.approx(0.7173)
    assert CE.ev_credits(1000, "ON", 2026) < CE.ev_credits(1000, "ON", 2025)


# ---------------------------------------------------------- TC-05..07 biogas
def test_tc05_biogas_s95():
    # (67.8 - 22) x 10,000 x 18.57 x 1e-6 = 45.8 x 0.1857
    assert CE.biogas_s95_credits(10_000, 22) == pytest.approx(8.50506)


def test_tc06_biogas_s96_alberta_capped_at_96():
    # CI_elec = 18 x 185,700 / 60,000 = 55.71 ; CI_prov = min(218, 96) = 96
    # (96 - 55.71) x 60,000 x 1e-6 = 2.4174
    assert CE.biogas_electricity_ci(18, 10_000, 60_000) == pytest.approx(55.71)
    assert CE.provincial_ci_for_s96("AB") == 96
    assert CE.biogas_s96_credits(10_000, 18, 60_000, 60_000, "AB") == pytest.approx(2.4174)


def test_tc07_biogas_s96_low_ci_grid_gives_zero():
    # BC grid 11 < CI_elec 55.71 -> no credits
    assert CE.biogas_s96_credits(10_000, 18, 60_000, 60_000, "BC") == 0.0


def test_tc08_s95_3_efficiency_threshold():
    # (60,000 + 80,000) / 185,700 = 0.7539 > 0.7
    r = CE.s95_3_efficiency(60_000, 80_000, 10_000)
    assert r == pytest.approx(0.75390, rel=1e-4)
    assert r > P.S95_3_MIN_EFFICIENCY


# ---------------------------------------------------------- TC-09..10 RNG
def test_tc09_rng_pipeline_s95():
    # (67.8 - 38) x 10,000 x 38 x 1e-6 = 29.8 x 0.38
    assert CE.rng_s95_credits(10_000, 38) == pytest.approx(11.324)


def test_tc10_rng_vehicles_s99():
    # CIdiff1 = 86.6 - 10 = 76.6 ; CIdiff2 = 67.8 - 67.8 = 0 ; x 0.38
    assert CE.rng_vehicle_s99_credits(10_000, 10, 2025) == pytest.approx(29.108)


# ---------------------------------------------------------- TC-11..13 edge cases
def test_tc11_zero_and_negative_quantities():
    assert CE.biogas_s95_credits(0, 22) == 0.0
    assert CE.ev_credits(0, "ON", 2025) == 0.0


def test_tc12_ci_above_reference_never_negative():
    assert CE.rng_s95_credits(10_000, 80) == 0.0


def test_tc13_units_kwh_vs_wh():
    # A Wh value passed as kWh would inflate credits 1000x - guard is in cleaning
    assert CE.ev_credits(1_000_000, "ON", 2025) == pytest.approx(1000 * CE.ev_credits(1000, "ON", 2025))
