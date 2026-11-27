-- =====================================================================
-- CFR Carbon Credit Analytics - analysis queries (MySQL 8.0+ / MariaDB 10.6+)
-- All credit figures are ESTIMATES on SIMULATED data.
-- =====================================================================
USE cfr_analytics;

-- ---------------------------------------------------------------------
-- VIEWS
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_project_quarter_credits AS
SELECT  p.project_id, p.client_id, p.project_type, p.province, p.pathway,
        p.registration_status, cc.quarter,
        SUM(cc.credits_base_t)          AS credits_t,
        SUM(cc.credits_eer_scenario_t)  AS credits_eer_scenario_t,
        SUM(CASE WHEN cc.credit_eligible = 0 THEN 1 ELSE 0 END) AS quarantined_records
FROM    projects p
JOIN    credit_calculations cc ON cc.project_id = p.project_id
GROUP BY p.project_id, p.client_id, p.project_type, p.province, p.pathway,
         p.registration_status, cc.quarter;

CREATE OR REPLACE VIEW v_portfolio_kpis AS
SELECT  COUNT(DISTINCT p.client_id)                                       AS clients,
        COUNT(DISTINCT p.project_id)                                      AS projects,
        ROUND(SUM(CASE WHEN p.registration_status = 'Registered'
                       THEN cc.credits_base_t END), 0)                    AS creatable_credits_t,
        ROUND(SUM(CASE WHEN p.registration_status <> 'Registered'
                       THEN cc.credits_base_t END), 0)                    AS potential_credits_t
FROM    projects p
JOIN    credit_calculations cc ON cc.project_id = p.project_id;

-- Q01  Portfolio KPIs
SELECT * FROM v_portfolio_kpis;

-- Q02  Revenue range by client - aggregate first, then CROSS JOIN prices (avoids fan-out)
WITH client_credits AS (
    SELECT p.client_id, SUM(v.credits_t) AS credits_t
    FROM   projects p JOIN v_project_quarter_credits v ON v.project_id = p.project_id
    WHERE  p.registration_status = 'Registered'
    GROUP BY p.client_id
)
SELECT  c.client_id, c.client_name, ROUND(cc.credits_t, 1) AS credits_t,
        s.scenario, s.price_cad_per_credit,
        ROUND(cc.credits_t * s.price_cad_per_credit, 0) AS revenue_cad
FROM    client_credits cc
JOIN    clients c ON c.client_id = cc.client_id
CROSS JOIN credit_price_scenarios s
ORDER BY c.client_id, s.price_cad_per_credit;

-- Q03  Provincial performance
SELECT  p.province, pe.electricity_ci_gco2e_mj AS grid_ci,
        COUNT(DISTINCT p.project_id) AS projects,
        ROUND(SUM(cc.credits_base_t), 1) AS credits_t,
        ROUND(SUM(cc.energy_mj) / 1e6, 1) AS energy_tj
FROM    projects p
JOIN    provincial_electricity_ci pe ON pe.province = p.province
JOIN    credit_calculations cc ON cc.project_id = p.project_id
GROUP BY p.province, pe.electricity_ci_gco2e_mj
ORDER BY credits_t DESC;

-- Q04  Monthly credits by project type with month-over-month change (window LAG)
WITH m AS (
    SELECT p.project_type, cc.month, SUM(cc.credits_base_t) AS credits_t
    FROM   credit_calculations cc JOIN projects p ON p.project_id = cc.project_id
    GROUP BY p.project_type, cc.month
)
SELECT  project_type, month, ROUND(credits_t, 1) AS credits_t,
        ROUND(100 * (credits_t - LAG(credits_t) OVER (PARTITION BY project_type ORDER BY month))
              / NULLIF(LAG(credits_t) OVER (PARTITION BY project_type ORDER BY month), 0), 1) AS mom_pct
FROM    m
ORDER BY project_type, month;

-- Q05  Rank projects within each type (window RANK) and share of type total
SELECT  project_id, project_type, province, ROUND(credits_t, 1) AS credits_t,
        RANK() OVER (PARTITION BY project_type ORDER BY credits_t DESC) AS rank_in_type,
        ROUND(100 * credits_t / SUM(credits_t) OVER (PARTITION BY project_type), 1) AS pct_of_type
FROM (
    SELECT p.project_id, p.project_type, p.province, SUM(cc.credits_base_t) AS credits_t
    FROM   projects p JOIN credit_calculations cc ON cc.project_id = p.project_id
    GROUP BY p.project_id, p.project_type, p.province
) t
ORDER BY project_type, rank_in_type;

-- Q06  Projects earning more than the portfolio average per project (subquery)
SELECT  p.project_id, p.description, ROUND(SUM(cc.credits_base_t), 1) AS credits_t
FROM    projects p JOIN credit_calculations cc ON cc.project_id = p.project_id
GROUP BY p.project_id, p.description
HAVING  SUM(cc.credits_base_t) > (
        SELECT AVG(project_total) FROM (
            SELECT SUM(credits_base_t) AS project_total
            FROM   credit_calculations GROUP BY project_id) x)
ORDER BY credits_t DESC;

-- ---------------------------------------------------------------------
-- INDEPENDENT RECALCULATION (SQL vs Python) - calculation testing
-- ---------------------------------------------------------------------
-- Q07  EV credits recomputed in SQL from sessions + regulatory tables
--      credits = (EER x CIref - CI_grid) x kWh x 3.6 x 1e-6, floored at 0
WITH sql_calc AS (
    SELECT e.project_id,
           SUM(GREATEST(0, (r.eer_statutory_electricity * r.reference_ci_liquid
                            - pe.electricity_ci_gco2e_mj)) * e.energy_delivered * 3.6 / 1e6) AS sql_credits
    FROM   ev_charging_sessions e
    JOIN   projects p                    ON p.project_id = e.project_id
    JOIN   provincial_electricity_ci pe  ON pe.province = p.province
    JOIN   cfr_reference_parameters r    ON r.compliance_year = YEAR(e.session_start)
    WHERE  e.credit_eligible = 1
    GROUP BY e.project_id
), py_calc AS (
    SELECT project_id, SUM(credits_base_t) AS py_credits
    FROM   credit_calculations WHERE credit_pathway LIKE 'EV%' GROUP BY project_id
)
SELECT  s.project_id, ROUND(s.sql_credits, 4) AS sql_credits, ROUND(py.py_credits, 4) AS python_credits,
        ROUND(s.sql_credits - py.py_credits, 4) AS difference,
        CASE WHEN ABS(s.sql_credits - py.py_credits) < 0.01 THEN 'PASS' ELSE 'FAIL' END AS test
FROM    sql_calc s JOIN py_calc py ON py.project_id = s.project_id
ORDER BY s.project_id;

-- Q08  Biogas s.95 and pipeline RNG s.95 recomputed in SQL
--      credits = (67.8 - CI) x m3 x energy density x 1e-6
SELECT  p.project_id, p.pathway,
        ROUND(SUM(GREATEST(0, r.reference_ci_gaseous - p.assumed_ci_gco2e_mj)
              * CASE p.pathway WHEN 'BIOGAS_S95' THEN b.biogas_creditable_m3 * 18.57 END / 1e6), 3) AS sql_credits,
        (SELECT ROUND(SUM(credits_base_t), 3) FROM credit_calculations c
          WHERE c.project_id = p.project_id) AS python_credits
FROM    projects p
JOIN    biogas_production b         ON b.project_id = p.project_id AND b.credit_eligible = 1
JOIN    cfr_reference_parameters r  ON r.compliance_year = YEAR(b.record_date)
WHERE   p.pathway = 'BIOGAS_S95'
GROUP BY p.project_id, p.pathway;

SELECT  p.project_id,
        ROUND(SUM(GREATEST(0, 67.8 - p.assumed_ci_gco2e_mj) * g.pipeline_injection_m3 * 38 / 1e6), 3) AS sql_credits,
        (SELECT ROUND(SUM(credits_base_t), 3) FROM credit_calculations c
          WHERE c.project_id = p.project_id) AS python_credits
FROM    projects p
JOIN    rng_production g ON g.project_id = p.project_id AND g.credit_eligible = 1
WHERE   p.pathway = 'RNG_S95'
GROUP BY p.project_id;

-- ---------------------------------------------------------------------
-- OPERATIONS ANALYTICS
-- ---------------------------------------------------------------------
-- Q09  Biogas performance: yield per tonne, methane, leakage rate, parasitic load
SELECT  p.project_id, b.feedstock_type,
        ROUND(SUM(b.biogas_m3) / NULLIF(SUM(b.feedstock_tonnes), 0), 1)            AS m3_per_tonne,
        ROUND(AVG(b.methane_pct), 1)                                              AS avg_ch4_pct,
        ROUND(100 * SUM(b.methane_leakage_m3) / SUM(b.biogas_m3 * b.methane_pct / 100), 2) AS ch4_leak_pct,
        ROUND(SUM(b.electricity_consumed_kwh) / SUM(b.biogas_m3), 3)              AS kwh_per_m3
FROM    biogas_production b JOIN projects p ON p.project_id = b.project_id
WHERE   b.credit_eligible = 1
GROUP BY p.project_id, b.feedstock_type
ORDER BY ch4_leak_pct DESC;

-- Q10  RNG economics: production cost per GJ vs credit value per GJ
SELECT  p.project_id, p.pathway,
        ROUND(SUM(g.energy_content_mj) / 1e3, 0)                              AS energy_gj,
        ROUND(AVG(g.methane_purity_pct), 2)                                   AS avg_purity_pct,
        ROUND(SUM(g.production_cost_cad) / (SUM(g.energy_content_mj) / 1e3), 2) AS cost_cad_per_gj,
        ROUND(cr.credits * 142.19 / (SUM(g.energy_content_mj) / 1e3), 2)      AS credit_value_cad_per_gj_base
FROM    rng_production g
JOIN    projects p ON p.project_id = g.project_id
JOIN   (SELECT project_id, SUM(credits_base_t) AS credits FROM credit_calculations GROUP BY project_id) cr
        ON cr.project_id = p.project_id
WHERE   g.credit_eligible = 1
GROUP BY p.project_id, p.pathway, cr.credits
ORDER BY credit_value_cad_per_gj_base DESC;

-- Q11  EV station utilisation and top 3 stations per project (window ROW_NUMBER)
WITH st AS (
    SELECT s.project_id, s.station_id, s.charger_type, s.rated_kw,
           COUNT(*) AS sessions, SUM(e.energy_delivered) AS kwh,
           SUM(e.charging_revenue_cad) AS revenue,
           SUM(e.energy_delivered) / (s.rated_kw * 8760) AS capacity_factor
    FROM   ev_stations s JOIN ev_charging_sessions e ON e.station_id = s.station_id
    WHERE  e.credit_eligible = 1
    GROUP BY s.project_id, s.station_id, s.charger_type, s.rated_kw
)
SELECT * FROM (
    SELECT st.*, ROW_NUMBER() OVER (PARTITION BY project_id ORDER BY kwh DESC) AS rn
    FROM st) x
WHERE rn <= 3
ORDER BY project_id, rn;

-- Q12  EV charging by vehicle type
SELECT  e.vehicle_type, COUNT(*) AS sessions,
        ROUND(AVG(e.energy_delivered), 1) AS avg_kwh, ROUND(AVG(e.duration_min), 0) AS avg_min,
        ROUND(SUM(e.charging_revenue_cad) / SUM(e.energy_delivered), 3) AS revenue_per_kwh
FROM    ev_charging_sessions e
WHERE   e.credit_eligible = 1
GROUP BY e.vehicle_type
ORDER BY sessions DESC;

-- ---------------------------------------------------------------------
-- DATA QUALITY & COMPLIANCE
-- ---------------------------------------------------------------------
-- Q13  Data-quality issues by table and severity
SELECT source_table, severity, COUNT(*) AS issues
FROM   dq_issues GROUP BY source_table, severity
ORDER BY source_table, FIELD(severity, 'High', 'Medium', 'Low', 'Info');

-- Q14  Quarantine rate per project (records excluded from credits)
SELECT  project_id,
        COUNT(*) AS records,
        SUM(credit_eligible = 0) AS quarantined,
        ROUND(100 * SUM(credit_eligible = 0) / COUNT(*), 2) AS quarantine_pct
FROM    credit_calculations
GROUP BY project_id
ORDER BY quarantine_pct DESC;

-- Q15  Reconciliation: client estimates vs calculated credits (>1% and >0.5 t = investigate)
SELECT  rr.project_id, rr.reporting_period, rr.client_estimated_credits,
        ROUND(v.credits_t, 2) AS calculated_credits,
        ROUND(100 * (rr.client_estimated_credits - v.credits_t) / NULLIF(v.credits_t, 0), 2) AS variance_pct,
        CASE WHEN v.credits_t = 0 AND rr.client_estimated_credits = 0 THEN 'Zero credits'
             WHEN ABS(rr.client_estimated_credits - v.credits_t) <= 0.5
               OR ABS(rr.client_estimated_credits - v.credits_t) / NULLIF(v.credits_t, 0) <= 0.01 THEN 'OK'
             ELSE 'Investigate' END AS status
FROM    regulatory_reports rr
JOIN    v_project_quarter_credits v
        ON v.project_id = rr.project_id AND v.quarter = RIGHT(rr.reporting_period, 2)
ORDER BY ABS(rr.client_estimated_credits - v.credits_t) DESC
LIMIT 15;

-- Q16  Missing quarterly reports (anti-join)
SELECT  p.project_id, q.reporting_period
FROM    projects p
CROSS JOIN (SELECT '2025-Q1' AS reporting_period UNION ALL SELECT '2025-Q2'
            UNION ALL SELECT '2025-Q3' UNION ALL SELECT '2025-Q4') q
LEFT JOIN regulatory_reports rr
       ON rr.project_id = p.project_id AND rr.reporting_period = q.reporting_period
WHERE   rr.report_id IS NULL;

-- Q17  Late submissions and documentation gaps
SELECT  rr.project_id, rr.reporting_period, rr.submission_deadline, rr.submitted_date,
        DATEDIFF(rr.submitted_date, rr.submission_deadline) AS days_late,
        rr.supporting_documentation, rr.verification_status
FROM    regulatory_reports rr
WHERE   rr.submitted_date > rr.submission_deadline
     OR rr.supporting_documentation <> 'Complete'
ORDER BY days_late DESC;

-- Q18  Double-counting check: facilities shared by biogas and RNG projects
SELECT  b.facility_id,
        GROUP_CONCAT(DISTINCT b.project_id) AS biogas_project,
        (SELECT GROUP_CONCAT(DISTINCT project_id) FROM rng_production g WHERE g.facility_id = b.facility_id) AS rng_project,
        ROUND(SUM(b.biogas_to_upgrader_m3), 0) AS biogas_sent_to_upgrader_m3,
        ROUND(SUM(b.biogas_creditable_m3), 0)  AS biogas_credited_m3,
        (SELECT ROUND(SUM(raw_biogas_input_m3), 0) FROM rng_production g WHERE g.facility_id = b.facility_id) AS rng_raw_input_m3
FROM    biogas_production b
WHERE   b.facility_id IN (SELECT facility_id FROM rng_production)
GROUP BY b.facility_id;

-- Q19  Projects pending registration: potential credits at risk
SELECT  p.project_id, p.description, p.registration_status, p.eligibility,
        ROUND(SUM(cc.credits_base_t), 1) AS potential_credits_t,
        ROUND(SUM(cc.credits_base_t) * 142.19, 0) AS potential_value_base_cad
FROM    projects p JOIN credit_calculations cc ON cc.project_id = p.project_id
WHERE   p.registration_status <> 'Registered'
GROUP BY p.project_id, p.description, p.registration_status, p.eligibility;

-- Q20  EER election sensitivity - which EV projects depend on the Specifications EER?
SELECT  p.project_id, p.province, pe.electricity_ci_gco2e_mj AS grid_ci,
        ROUND(SUM(cc.credits_base_t), 1)         AS credits_eer_2_5,
        ROUND(SUM(cc.credits_eer_scenario_t), 1) AS credits_specs_eer_scenario,
        ROUND(SUM(cc.credits_eer_scenario_t) - SUM(cc.credits_base_t), 1) AS uplift_t
FROM    projects p
JOIN    provincial_electricity_ci pe ON pe.province = p.province
JOIN    credit_calculations cc ON cc.project_id = p.project_id
WHERE   p.project_type = 'EV'
GROUP BY p.project_id, p.province, pe.electricity_ci_gco2e_mj
ORDER BY uplift_t DESC;
