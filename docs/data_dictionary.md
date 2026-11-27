# Data dictionary

`data/raw` holds the generated data with defects injected. `data/cleaned` holds the validated
output. `data/powerbi` holds the star schema. `data/reference` holds the real regulatory values.

## Record counts (raw)

| Dataset | Rows | Grain |
|---|---|---|
| clients | 10 | client |
| projects | 20 | project (6 biogas, 6 RNG, 8 EV) |
| biogas_production | 2,211 | project-day, includes duplicates |
| rng_production | 2,211 | project-day, includes duplicates |
| ev_stations | 75 | charger |
| ev_charging_sessions | 15,503 | session, includes duplicates |
| regulatory_reports | 79 | project-quarter (one row deliberately missing) |
| **Total** | **20,109** | |

## Key columns

**projects**

| Column | Description |
|---|---|
| `pathway` | Credit method: BIOGAS_S95, BIOGAS_S96, RNG_S95, RNG_S99, EV_S101 or EV_S102 |
| `assumed_ci_gco2e_mj` | Fuel CI. An ASSUMPTION, blank for EV projects |
| `facility_id` | Physical site. A shared value means a double-counting risk |
| `registration_status` | Registered, or Pending registration |
| `verification_status` | Verified, In progress or Not started |

**biogas_production**

| Column | Description |
|---|---|
| `biogas_m3` | Total biogas produced |
| `biogas_to_upgrader_m3` | Volume sent to an RNG upgrader. Not creditable as biogas |
| `biogas_creditable_m3` | `biogas_m3` minus volume sent to the upgrader (cleaned data only) |
| `methane_pct` | CH4 content |
| `methane_leakage_m3` | Fugitive CH4 |
| `electricity_generated_kwh` | CHP electricity output |
| `electricity_consumed_kwh` | Parasitic load |
| `heat_used_mj` | Useful heat. Used in the s.95(3) efficiency test |

**rng_production**

| Column | Description |
|---|---|
| `raw_biogas_input_m3` | Raw biogas into the upgrader |
| `rng_produced_m3` | Upgraded RNG output |
| `methane_purity_pct` | CH4 purity of the RNG |
| `energy_content_mj` | RNG energy, checked as m3 x 38 |
| `pipeline_injection_m3` | Volume injected into the pipeline |
| `vehicle_fuel_dispensed_m3` | Volume supplied to vehicles; s.99 projects only |
| `transport_diesel_l` | Diesel used to haul feedstock |
| `production_cost_cad` | Daily production cost |

**ev_charging_sessions**

| Column | Description |
|---|---|
| `energy_delivered` | kWh after cleaning |
| `energy_unit` | Unit of `energy_delivered` |
| `duration_min` | Session length in minutes |
| `grid_ci_gco2e_mj` | Schedule 6 value for the station's province |
| `charging_revenue_cad` | Revenue from the session |
| `vehicle_type` | Vehicle class charged |

**regulatory_reports**

| Column | Description |
|---|---|
| `client_estimated_credits` | The client's own quarterly estimate. Some contain deliberate errors |
| `submission_deadline` | Per s.121 |
| `submitted_date` | Actual submission date |
| `supporting_documentation` | Completeness status of the evidence package |

**Columns added by cleaning**

| Column | Description |
|---|---|
| `dq_flags` | Semicolon list of the issues found on the row |
| `credit_eligible` | False means quarantined (earns no credits) |

**credit_calculations**

One row per source record and pathway.

| Column | Description |
|---|---|
| `quantity` | Volume or energy credited |
| `energy_mj` | Energy basis for the credit |
| `ci_fuel_gco2e_mj` | CI of the fuel or energy |
| `ci_reference_gco2e_mj` | Reference CI it is credited against |
| `eer` | Energy efficiency ratio applied |
| `ci_diff` | CIdiff |
| `credits_base_t` | Estimated credits, base case |
| `credits_eer_scenario_t` | Estimated credits under the Specifications EER scenario |
| `credit_status` | Creatable, Potential or Quarantined |

**data/raw/_injected_defects.csv**

The ground-truth ledger of every injected defect. It is used only to score detection, and the
validator never reads it.
