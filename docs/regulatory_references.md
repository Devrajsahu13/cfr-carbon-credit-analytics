# Regulatory references

Checked November 2026 against the Justice Laws consolidation of SOR/2022-140, which was last
amended 2024-09-30. Values are restated here, not quoted. Always confirm against the current text.

## Values used

**Schedule 1 - Reference CI (gCO2e/MJ)**

| Fuel | 2022-23 | 2024 | 2025 | 2026 | 2027 | 2028 | 2029 | 2030+ |
|---|---|---|---|---|---|---|---|---|
| Liquid | 89.2 | 87.9 | 86.6 | 85.3 | 84.0 | 82.7 | 81.4 | 80.1 |
| Gaseous (biogas, RNG, H2) | 67.8 | 67.8 | 67.8 | 67.8 | 67.8 | 67.8 | 67.8 | 67.8 |

**Schedule 2 - Energy density**
- Biogas: 18.57 MJ/m3
- RNG: 38 MJ/m3
- CNG: 38 MJ/m3
- Hydrogen: 141.8 MJ/kg
- Diesel: 38,650 MJ/m3
- Gasoline: 34,690 MJ/m3
- Electricity: 3.6 MJ/kWh (per s.101(2))

**Schedule 6 s.9 - Grid electricity CI (gCO2e/MJ)**

| Province | CI |
|---|---|
| ON | 14 |
| QC | 5 |
| NS | 224 |
| NB | 89 |
| MB | 7 |
| BC | 11 |
| PE | 2 |
| SK | 237 |
| AB | 218 |
| NL | 16 |
| YT | 30 |
| NT | 71 |
| NU | 313 |

**Schedule 6 s.1 - Fixed default CI (gCO2e/MJ)**

| Year | 2022-23 | 2024 | 2025 | 2026 | 2027 | 2028 | 2029 | 2030+ |
|---|---|---|---|---|---|---|---|---|
| Default CI | 80 | 79 | 78 | 77 | 76 | 74 | 73 | 72 |

**Sections**
- **s.5:** CI limits. Gasoline: 91.5 in 2023, falling to 81.0 in 2030. Diesel: 89.5, falling to 79.0.
  Baselines: gasoline 95, diesel 93.
- **s.95:** gaseous-class credits.
  - s.95(2): excludes biogas converted to RNG (double counting).
  - s.95(3): (E + H) / (Q x D) must exceed 0.7 when biogas makes electricity.
- **s.96:** biogas used to produce electricity. The provincial CI used is the lesser of the
  Schedule 6 value, the Specifications value and 96.
- **s.99(3):** compressed or liquefied RNG supplied to vehicles. Uses CIdiff1 + CIdiff2.
- **s.101 / s.102:** EV charging. CIdiff = EER x CIref - CIe. The EER is either the Jan-1
  Specifications value or 2.5, at the creator's election.
- **s.103:** a charging-network operator must reinvest credit revenue in Canadian EV
  infrastructure or incentives within 2 years.
- **s.120(1):** annual credit-creation report due April 30 of the following year.
- **s.121(1):** quarterly credit-creation reports due:
  - June 30 (covers Q1)
  - Sept 30 (Q2)
  - Dec 31 (Q3)
  - Mar 31 of the next year (Q4)
- **s.131:** verification reports accompany the report they verify.

## Market data
- ECCC Credit Market Data Report (June 2024): 2022-23 average price $133.
- ECCC 2024 Quarterly Credit Market Report: 2024 average $157.07, range $3.52-$280.
- ECCC Q2 2025 Quarterly Credit Market Report: average $142.19, with more than 2.28 M credits created.
- IETA CFR Business Brief (Sept 2025): backstop / compliance-fund purchase at CAD $350 per credit.

## Links
- SOR/2022-140 full text: https://laws-lois.justice.gc.ca/eng/regulations/SOR-2022-140/
- Schedule 1: https://www.laws.justice.gc.ca/eng/regulations/SOR-2022-140/page-18.html
- Schedule 2: https://www.laws-lois.justice.gc.ca/eng/regulations/SOR-2022-140/page-19.html
- ss.93-99: https://www.laws-lois.justice.gc.ca/eng/regulations/SOR-2022-140/page-11.html
- ss.101-104: https://www.laws-lois.justice.gc.ca/eng/regulations/SOR-2022-140/page-12.html
- ss.120-121: https://laws.justice.gc.ca/eng/regulations/SOR-2022-140/page-14.html
- ECCC compliance overview: https://www.canada.ca/en/environment-climate-change/services/managing-pollution/energy-production/fuel-regulations/clean-fuel-regulations/compliance.html
- 2024 credit market summary (Canadian Biogas Association): https://biogasassociation.ca/news_and_events/entry/insights_from_the_2024_cfr_credit_market_report
- Q2 2025 credit market summary (BC Bioenergy Network): https://bcbioenergy.ca/news/eccc-released-q2-2025-clean-fuel-regulations-credit-market-report/
- IETA brief: https://www.ieta.org/uploads/wp-content/2025/09/IETA_Business_Brief-Canada-Clean-Fuel-Regilation-CFR-September_2025finalone.pdf

## Not verified - must be checked before real use
- The EER values in the *Specifications for Fuel LCA Model CI Calculations*. The 3.4 (LDV) and
  5.0 (HDV) used here are scenario placeholders. They are similar to values used in comparable
  programs and in ECCC's 2020 proposal, which used 4.1 / 5.0.
- The CI of fossil natural gas under s.75(6).
- The provincial CI values in the Specifications, which s.96(4) also caps against.
- Verification deadlines.
