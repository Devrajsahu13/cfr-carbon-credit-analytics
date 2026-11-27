# Annual Credit-Creation Summary - Compliance Period 2025 (s.120 template)

> **SIMULATED DATA - ESTIMATED CREDITS ONLY.** Not a regulatory submission. Regulatory parameters are real (SOR/2022-140); operational data and clients are fictional.

Due date for the real report: **April 30, 2026** (s.120(1)).

| Metric | Value |
|---|---|
| Estimated credits, registered projects | 61,702 t CO2e |
| Potential credits, projects pending registration | 748 t CO2e |
| Value - Low ($133.00, 2022-23 avg) | $8,206,368 |
| Value - Base ($142.19, Q2 2025 avg) | $8,773,409 |
| Value - High ($157.07, 2024 avg) | $9,691,535 |
| Value - Ceiling ($350, compliance fund) | $21,595,705 |

## Credits by project
| project_id   | client                                      | province   | credit_pathway   | cfr_section   | registration_status   |   credits_t | value_base_cad   |
|:-------------|:--------------------------------------------|:-----------|:-----------------|:--------------|:----------------------|------------:|:-----------------|
| P01          | Northfield Agri-Energy Ltd. (SIMULATED)     | ON         | BIOGAS_S95       | s.95          | Registered            |      1334.9 | $189,811         |
| P02          | Prairie Bovine Renewables Inc. (SIMULATED)  | AB         | BIOGAS_S96       | s.96          | Registered            |      1833.7 | $260,728         |
| P03          | Laurentian Organics Recovery (SIMULATED)    | QC         | BIOGAS_S95       | s.95          | Registered            |      2788.4 | $396,477         |
| P04          | Saskatoon Hog & Power Co-op (SIMULATED)     | SK         | BIOGAS_S96       | s.96          | Registered            |       502.9 | $71,502          |
| P05          | Atlantic Water Utilities Corp. (SIMULATED)  | NS         | BIOGAS_S96       | s.96          | Registered            |       392.4 | $55,793          |
| P06          | Red River Foods Processing (SIMULATED)      | MB         | BIOGAS_S95       | s.95          | Pending registration  |       748.3 | $106,394         |
| P07          | Northfield Agri-Energy Ltd. (SIMULATED)     | ON         | RNG_S95          | s.95          | Registered            |     10344.5 | $1,470,882       |
| P08          | Coastal Landfill Gas Partners (SIMULATED)   | BC         | RNG_S95          | s.95          | Registered            |     13325.2 | $1,894,713       |
| P09          | Laurentian Organics Recovery (SIMULATED)    | QC         | RNG_S95          | s.95          | Registered            |      2963.7 | $421,403         |
| P10          | Prairie Bovine Renewables Inc. (SIMULATED)  | AB         | RNG_S95          | s.95          | Registered            |      3325.9 | $472,916         |
| P10          | Prairie Bovine Renewables Inc. (SIMULATED)  | AB         | RNG_S99          | s.99(3)       | Registered            |      8163.7 | $1,160,792       |
| P11          | GreenRoute Logistics (SIMULATED)            | ON         | RNG_S95          | s.95          | Registered            |      3047.4 | $433,307         |
| P11          | GreenRoute Logistics (SIMULATED)            | ON         | RNG_S99          | s.99(3)       | Registered            |      8464.8 | $1,203,614       |
| P12          | Atlantic Water Utilities Corp. (SIMULATED)  | NB         | RNG_S95          | s.95          | Registered            |      4840.1 | $688,208         |
| P13          | VoltWay Charging Network (SIMULATED)        | ON         | EV_S102          | s.102         | Registered            |        84.5 | $12,008          |
| P14          | VoltWay Charging Network (SIMULATED)        | QC         | EV_S102          | s.102         | Registered            |        69.3 | $9,858           |
| P15          | Coastal Landfill Gas Partners (SIMULATED)   | BC         | EV_S102          | s.102         | Registered            |        61.8 | $8,786           |
| P16          | Saskatoon Hog & Power Co-op (SIMULATED)     | AB         | EV_S101          | s.101         | Registered            |         0   | $0               |
| P17          | GreenRoute Logistics (SIMULATED)            | ON         | EV_S101          | s.101         | Registered            |       148.7 | $21,143          |
| P18          | TransCanada Plug Fleet Services (SIMULATED) | NS         | EV_S102          | s.102         | Registered            |         0   | $0               |
| P19          | Red River Foods Processing (SIMULATED)      | MB         | EV_S101          | s.101         | Registered            |        10.3 | $1,470           |
| P20          | TransCanada Plug Fleet Services (SIMULATED) | SK         | EV_S101          | s.101         | Pending registration  |         0   | $0               |

## Reconciliation exceptions vs client estimates
| project_id   | reporting_period   |   client_estimated_credits |   calculated_credits |   variance_pct | reconciliation_status   | suspected_root_cause                                                                                       |
|:-------------|:-------------------|---------------------------:|---------------------:|---------------:|:------------------------|:-----------------------------------------------------------------------------------------------------------|
| P02          | 2025-Q2            |                    1585.46 |               475.91 |         233.14 | Investigate             | Likely: Used uncapped provincial CI (ignored s.96(4) 96 g/MJ cap) (expected ratio 3.331, observed 3.331)   |
| P03          | 2025-Q1            |                    1167.53 |               634.26 |          84.08 | Investigate             | Likely: Included biogas sent to RNG upgrader (s.95(2) double count) (expected ratio 1.818, observed 1.820) |
| P07          | 2025-Q3            |                    4162.32 |              2552.51 |          63.07 | Investigate             | Likely: Applied liquid-class reference CI to pipeline RNG (expected ratio 1.631, observed 1.631)           |
| P14          | 2025-Q3            |                      20.78 |                18.97 |           9.54 | Investigate             | Unexplained (ratio 1.087) - request client workpapers                                                      |
| P17          | 2025-Q4            |                      48.21 |                34.55 |          39.52 | Investigate             | Likely: Used EER 3.4 without documented election (expected ratio 1.385, observed 1.386)                    |
| P18          | 2025-Q3            |                     nan    |                 0    |         nan    | Missing client report   | nan                                                                                                        |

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
