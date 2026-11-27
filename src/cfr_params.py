"""
Canadian Clean Fuel Regulations (SOR/2022-140) parameters used by this project.

Every value below is taken from a public source and tagged with that source.
Values marked ASSUMPTION are NOT regulatory values: they are modelling
choices that a real project would replace with an approved, project-specific
number (e.g. a carbon intensity approved under s.85(1)).

Last checked: 2026-11 against the Justice Laws consolidation of SOR/2022-140
(current to 2026, last amended 2024-09-30).
"""

# ---------------------------------------------------------------------------
# Schedule 1 - Reference carbon intensity (gCO2e/MJ) by compliance period
# Source: SOR/2022-140, Schedule 1
# ---------------------------------------------------------------------------
REFERENCE_CI_LIQUID = {  # item 1 - liquid class (used for EV, CNG/RNG in vehicles)
    2022: 89.2, 2023: 89.2, 2024: 87.9, 2025: 86.6, 2026: 85.3,
    2027: 84.0, 2028: 82.7, 2029: 81.4, 2030: 80.1,
}
REFERENCE_CI_GASEOUS = 67.8  # item 2 - biogas, RNG or hydrogen (all years)
REFERENCE_CI_PROPANE = 75.4  # item 3 - renewable propane (all years)

# ---------------------------------------------------------------------------
# Schedule 2 - Energy density of fuels
# Source: SOR/2022-140, Schedule 2
# ---------------------------------------------------------------------------
ENERGY_DENSITY = {
    "biogas_MJ_per_m3": 18.57,
    "rng_MJ_per_m3": 38.0,
    "cng_MJ_per_m3": 38.0,
    "hydrogen_MJ_per_kg": 141.8,
    "lng_MJ_per_kg": 55.21,
    "gasoline_MJ_per_m3": 34_690,
    "diesel_MJ_per_m3": 38_650,
    "electricity_MJ_per_kWh": 3.6,  # s.101(2) / s.102(2) "D"
}

# ---------------------------------------------------------------------------
# Schedule 6, s.9 - Carbon intensity of electricity by province (gCO2e/MJ)
# Source: SOR/2022-140, Schedule 6, section 9
# ---------------------------------------------------------------------------
PROVINCIAL_ELECTRICITY_CI = {
    "ON": 14, "QC": 5, "NS": 224, "NB": 89, "MB": 7, "BC": 11, "PE": 2,
    "SK": 237, "AB": 218, "NL": 16, "YT": 30, "NT": 71, "NU": 313,
}

# s.96(4): for biogas-to-electricity credits the provincial CI used is the
# LESSER of Schedule 6 s.9, the Specifications value, and 96 gCO2e/MJ.
S96_PROVINCIAL_CI_CAP = 96.0

# Schedule 6, s.1 - fixed default carbon intensity (gCO2e/MJ) by year
DEFAULT_CI_SCHEDULE6 = {
    2022: 80, 2023: 80, 2024: 79, 2025: 78, 2026: 77,
    2027: 76, 2028: 74, 2029: 73, 2030: 72,
}

# CI limits for gasoline / diesel (s.5) - context only, not used in credits
CI_LIMIT_GASOLINE = {2023: 91.5, 2030: 81.0}
CI_LIMIT_DIESEL = {2023: 89.5, 2030: 79.0}
BASELINE_CI = {"gasoline": 95.0, "diesel": 93.0}  # s.5(3)

# ---------------------------------------------------------------------------
# Energy efficiency ratio (EER) - s.101(2), s.102(2)
# A registered creator may elect the Jan-1 EER in the "Specifications for
# Fuel LCA Model CI Calculations" OR the statutory value 2.5. This project
# uses the statutory 2.5 as the base case because it is written in the
# Regulations themselves; the Specifications value is a scenario input.
# ---------------------------------------------------------------------------
EER_STATUTORY_ELECTRICITY = 2.5
EER_SPECIFICATIONS_SCENARIO = {  # ASSUMPTION - verify in current Specifications
    "LDV": 3.4,
    "HDV": 5.0,
}

# s.99(3) RNG supplied to vehicles uses CIdiff2 = CI(natural gas) - 67.8.
# ASSUMPTION: fossil natural gas CI set equal to the gaseous reference so
# CIdiff2 = 0 (conservative). Replace with the s.75(6) value when known.
NATURAL_GAS_CI_ASSUMPTION = 67.8

# s.95(3): biogas used to produce electricity earns s.95 credits only if
# (E_total + H) / (Q x D) > 0.7
S95_3_MIN_EFFICIENCY = 0.7

# ---------------------------------------------------------------------------
# Reporting deadlines - s.120(1) annual, s.121(1) quarterly
# ---------------------------------------------------------------------------
QUARTERLY_DEADLINES = {  # quarter -> (month, day, year_offset)
    "Q1": (6, 30, 0),
    "Q2": (9, 30, 0),
    "Q3": (12, 31, 0),
    "Q4": (3, 31, 1),
}
ANNUAL_REPORT_DEADLINE = (4, 30, 1)  # April 30 of the following year

# ---------------------------------------------------------------------------
# Credit market prices (CAD per credit = per tCO2e) - public ECCC data
# ---------------------------------------------------------------------------
CREDIT_PRICES = {
    "avg_2022_2023": 133.00,   # ECCC Credit Market Data Report (June 2024)
    "avg_2024": 157.07,        # ECCC 2024 Quarterly Credit Market Report
    "avg_Q2_2025": 142.19,     # ECCC Q2 2025 Quarterly Credit Market Report
    "compliance_fund_cap": 350.00,  # ceiling price (IETA brief, Sept 2025)
}
PRICE_SCENARIOS = {
    "Low": CREDIT_PRICES["avg_2022_2023"],
    "Base": CREDIT_PRICES["avg_Q2_2025"],
    "High": CREDIT_PRICES["avg_2024"],
    "Ceiling": CREDIT_PRICES["compliance_fund_cap"],
}

SOURCES = {
    "SOR/2022-140": "https://laws-lois.justice.gc.ca/eng/regulations/SOR-2022-140/",
    "Schedule 1": "https://www.laws.justice.gc.ca/eng/regulations/SOR-2022-140/page-18.html",
    "Schedule 2": "https://www.laws-lois.justice.gc.ca/eng/regulations/SOR-2022-140/page-19.html",
    "s.93-99": "https://www.laws-lois.justice.gc.ca/eng/regulations/SOR-2022-140/page-11.html",
    "s.101-104": "https://www.laws-lois.justice.gc.ca/eng/regulations/SOR-2022-140/page-12.html",
    "s.120-121": "https://laws.justice.gc.ca/eng/regulations/SOR-2022-140/page-14.html",
    "ECCC compliance categories": "https://www.canada.ca/en/environment-climate-change/services/managing-pollution/energy-production/fuel-regulations/clean-fuel-regulations/compliance.html",
    "ECCC 2024 credit market (via CBA)": "https://biogasassociation.ca/news_and_events/entry/insights_from_the_2024_cfr_credit_market_report",
    "ECCC Q2 2025 credit market (via BC Bioenergy)": "https://bcbioenergy.ca/news/eccc-released-q2-2025-clean-fuel-regulations-credit-market-report/",
    "IETA CFR brief Sept 2025": "https://www.ieta.org/uploads/wp-content/2025/09/IETA_Business_Brief-Canada-Clean-Fuel-Regilation-CFR-September_2025finalone.pdf",
}
