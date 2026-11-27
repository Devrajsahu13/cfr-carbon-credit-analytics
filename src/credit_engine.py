"""
Pathway-specific CFR credit estimation methods.

All functions return tonnes CO2e (1 CFR compliance credit = 1 tCO2e).
Negative CIdiff never creates negative credits; it returns 0 and the caller
records the reason. ESTIMATES ONLY - actual credits require registration,
approved carbon intensities and third-party verification.
"""
from __future__ import annotations

import cfr_params as P


def _floor0(x: float) -> float:
    return max(0.0, x)


# ---------------------------------------------------------------- biogas
def biogas_s95_credits(q_m3: float, ci_biogas: float,
                       energy_density: float = P.ENERGY_DENSITY["biogas_MJ_per_m3"]) -> float:
    """s.95(4): biogas displacing fuel in the gaseous class.
    credits = (CIref_gaseous - CI_biogas) x (Q x D) x 1e-6
    """
    ci_diff = P.REFERENCE_CI_GASEOUS - ci_biogas
    return _floor0(ci_diff * q_m3 * energy_density * 1e-6)


def s95_3_efficiency(e_total_mj: float, heat_mj: float, q_m3: float,
                     energy_density: float = P.ENERGY_DENSITY["biogas_MJ_per_m3"]) -> float:
    """s.95(3) test ratio (E_total + H) / (Q x D). Must exceed 0.7."""
    energy_in = q_m3 * energy_density
    return (e_total_mj + heat_mj) / energy_in if energy_in else 0.0


def provincial_ci_for_s96(province: str) -> float:
    """s.96(4): lesser of Schedule 6 s.9 value and 96 gCO2e/MJ.
    (Specifications value not modelled - see assumptions log A-07.)"""
    return min(P.PROVINCIAL_ELECTRICITY_CI[province], P.S96_PROVINCIAL_CI_CAP)


def biogas_electricity_ci(ci_biogas: float, q_m3: float, e_total_mj: float,
                          energy_density: float = P.ENERGY_DENSITY["biogas_MJ_per_m3"]) -> float:
    """s.96(2): CI_elec = CI_biogas x (Q x D) / E_total"""
    if e_total_mj <= 0:
        return float("inf")
    return ci_biogas * q_m3 * energy_density / e_total_mj


def biogas_s96_credits(q_m3: float, ci_biogas: float, e_total_mj: float,
                       e_credited_mj: float, province: str) -> float:
    """s.96(3): credits = (CI_prov - CI_elec) x E x 1e-6"""
    ci_elec = biogas_electricity_ci(ci_biogas, q_m3, e_total_mj)
    ci_diff = provincial_ci_for_s96(province) - ci_elec
    return _floor0(ci_diff * e_credited_mj * 1e-6)


# ---------------------------------------------------------------- RNG
def rng_s95_credits(q_m3: float, ci_rng: float,
                    energy_density: float = P.ENERGY_DENSITY["rng_MJ_per_m3"]) -> float:
    """s.95(4): RNG displacing natural gas (e.g. pipeline injection)."""
    return _floor0((P.REFERENCE_CI_GASEOUS - ci_rng) * q_m3 * energy_density * 1e-6)


def rng_vehicle_s99_credits(q_m3: float, ci_rng: float, year: int,
                            ci_natural_gas: float = P.NATURAL_GAS_CI_ASSUMPTION,
                            energy_density: float = P.ENERGY_DENSITY["rng_MJ_per_m3"]) -> float:
    """s.99(3): compressed RNG supplied to vehicles.
    credits = (CIdiff1 + CIdiff2) x (Q x D) x 1e-6
      CIdiff1 = CIref_liquid(year) - CI_rng
      CIdiff2 = CI_natural_gas - CIref_gaseous
    """
    ci_diff1 = P.REFERENCE_CI_LIQUID[year] - ci_rng
    ci_diff2 = ci_natural_gas - P.REFERENCE_CI_GASEOUS
    return _floor0((ci_diff1 + ci_diff2) * q_m3 * energy_density * 1e-6)


# ---------------------------------------------------------------- EV
def ev_credits(kwh: float, province: str, year: int,
               eer: float = P.EER_STATUTORY_ELECTRICITY,
               ci_electricity: float | None = None) -> float:
    """s.101(2) charging-site host / s.102(2) charging-network operator.
    credits = ((EER x CIref_liquid) - CI_e) x (Q_kWh x 3.6) x 1e-6
    """
    ci_e = P.PROVINCIAL_ELECTRICITY_CI[province] if ci_electricity is None else ci_electricity
    ci_diff = eer * P.REFERENCE_CI_LIQUID[year] - ci_e
    return _floor0(ci_diff * kwh * P.ENERGY_DENSITY["electricity_MJ_per_kWh"] * 1e-6)


def credit_factor_ev_t_per_mwh(province: str, year: int,
                               eer: float = P.EER_STATUTORY_ELECTRICITY) -> float:
    """Convenience: tonnes of credit per MWh delivered."""
    return ev_credits(1000, province, year, eer)
