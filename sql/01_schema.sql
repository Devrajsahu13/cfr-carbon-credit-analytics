-- =====================================================================
-- CFR Carbon Credit Analytics - relational schema (MySQL 8.0+)
-- SIMULATED DATA. Regulatory reference values from SOR/2022-140.
-- =====================================================================
DROP DATABASE IF EXISTS cfr_analytics;
CREATE DATABASE cfr_analytics CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE cfr_analytics;

-- ---------- reference (real regulatory values) ----------
CREATE TABLE cfr_reference_parameters (
    compliance_year              SMALLINT PRIMARY KEY,
    reference_ci_liquid          DECIMAL(6,2) NOT NULL COMMENT 'Schedule 1 item 1, gCO2e/MJ',
    reference_ci_gaseous         DECIMAL(6,2) NOT NULL COMMENT 'Schedule 1 item 2, gCO2e/MJ',
    default_ci_schedule6         DECIMAL(6,2) COMMENT 'Schedule 6 s.1',
    eer_statutory_electricity    DECIMAL(4,2) NOT NULL COMMENT 's.101(2)/s.102(2) election value',
    observed_avg_credit_price_cad DECIMAL(8,2) NULL,
    price_note                   VARCHAR(80),
    source                       VARCHAR(120)
);

CREATE TABLE provincial_electricity_ci (
    province                     CHAR(2) PRIMARY KEY,
    electricity_ci_gco2e_mj      DECIMAL(6,2) NOT NULL COMMENT 'Schedule 6 s.9',
    s96_ci_used                  DECIMAL(6,2) NOT NULL COMMENT 'lesser of Sch.6 s.9 and 96 (s.96(4))',
    ev_t_per_mwh_2025_eer_2_5    DECIMAL(8,4),
    ev_t_per_mwh_2025_eer_3_4_scenario DECIMAL(8,4),
    source                       VARCHAR(80)
);

CREATE TABLE credit_price_scenarios (
    scenario                     VARCHAR(20) PRIMARY KEY,
    price_cad_per_credit         DECIMAL(8,2) NOT NULL
);

-- ---------- master data ----------
CREATE TABLE clients (
    client_id     VARCHAR(5) PRIMARY KEY,
    client_name   VARCHAR(80) NOT NULL,
    hq_province   CHAR(2) NOT NULL,
    sector        VARCHAR(40)
);

CREATE TABLE projects (
    project_id            VARCHAR(5) PRIMARY KEY,
    client_id             VARCHAR(5) NOT NULL,
    project_type          ENUM('Biogas','RNG','EV') NOT NULL,
    province              CHAR(2) NOT NULL,
    pathway               VARCHAR(12) NOT NULL,
    description           VARCHAR(80),
    assumed_ci_gco2e_mj   DECIMAL(6,2) NULL COMMENT 'ASSUMPTION for biogas/RNG; EV uses grid CI',
    facility_id           VARCHAR(12) NULL,
    registration_status   VARCHAR(25) NOT NULL,
    eligibility           VARCHAR(15),
    cfr_section           VARCHAR(40),
    compliance_category   VARCHAR(50),
    verification_status   VARCHAR(15),
    ci_basis              VARCHAR(60),
    registration_date     DATE NULL,
    CONSTRAINT fk_proj_client FOREIGN KEY (client_id) REFERENCES clients(client_id),
    CONSTRAINT fk_proj_prov   FOREIGN KEY (province)  REFERENCES provincial_electricity_ci(province),
    INDEX ix_proj_type (project_type),
    INDEX ix_proj_facility (facility_id)
);

CREATE TABLE ev_stations (
    station_id     VARCHAR(12) PRIMARY KEY,
    project_id     VARCHAR(5) NOT NULL,
    city           VARCHAR(40),
    province       CHAR(2),
    latitude       DECIMAL(8,5),
    longitude      DECIMAL(9,5),
    charger_type   VARCHAR(12),
    rated_kw       DECIMAL(6,1),
    public_access  VARCHAR(3),
    commissioned   DATE,
    CONSTRAINT fk_st_proj FOREIGN KEY (project_id) REFERENCES projects(project_id)
);

-- ---------- operational facts (cleaned) ----------
CREATE TABLE biogas_production (
    record_id                 VARCHAR(8) PRIMARY KEY,
    project_id                VARCHAR(5) NOT NULL,
    facility_id               VARCHAR(12),
    record_date               DATE NULL,
    feedstock_type            VARCHAR(40),
    feedstock_tonnes          DECIMAL(10,2),
    biogas_m3                 DECIMAL(12,1),
    volume_unit               VARCHAR(4),
    methane_pct               DECIMAL(5,2),
    electricity_consumed_kwh  DECIMAL(12,1),
    electricity_generated_kwh DECIMAL(12,1),
    heat_used_mj              DECIMAL(14,0),
    methane_leakage_m3        DECIMAL(10,2),
    biogas_to_upgrader_m3     DECIMAL(12,1),
    end_use                   VARCHAR(40),
    dq_flags                  VARCHAR(200),
    credit_eligible           BOOLEAN NOT NULL,
    biogas_creditable_m3      DECIMAL(12,1),
    measured_energy_mj        DECIMAL(14,1),
    CONSTRAINT fk_bg_proj FOREIGN KEY (project_id) REFERENCES projects(project_id),
    INDEX ix_bg_proj_date (project_id, record_date)
);

CREATE TABLE rng_production (
    record_id                 VARCHAR(8) PRIMARY KEY,
    project_id                VARCHAR(5) NOT NULL,
    facility_id               VARCHAR(12),
    record_date               DATE NULL,
    raw_biogas_input_m3       DECIMAL(12,1),
    rng_produced_m3           DECIMAL(12,1),
    methane_purity_pct        DECIMAL(5,2),
    energy_content_mj         DECIMAL(14,0),
    pipeline_injection_m3     DECIMAL(12,1),
    vehicle_fuel_dispensed_m3 DECIMAL(12,1),
    transport_diesel_l        DECIMAL(10,1),
    electricity_consumed_kwh  DECIMAL(12,1),
    production_cost_cad       DECIMAL(12,2),
    dq_flags                  VARCHAR(200),
    credit_eligible           BOOLEAN NOT NULL,
    CONSTRAINT fk_rng_proj FOREIGN KEY (project_id) REFERENCES projects(project_id),
    INDEX ix_rng_proj_date (project_id, record_date)
);

CREATE TABLE ev_charging_sessions (
    session_id            VARCHAR(8) PRIMARY KEY,
    project_id            VARCHAR(5) NOT NULL,
    station_id            VARCHAR(12) NOT NULL,
    vehicle_type          VARCHAR(30),
    session_start         DATETIME NULL,
    session_end           DATETIME NULL,
    duration_min          DECIMAL(8,1),
    energy_delivered      DECIMAL(12,3) COMMENT 'kWh after cleaning',
    energy_unit           VARCHAR(4),
    grid_ci_gco2e_mj      DECIMAL(6,2),
    charging_revenue_cad  DECIMAL(10,2),
    dq_flags              VARCHAR(200),
    credit_eligible       BOOLEAN NOT NULL,
    CONSTRAINT fk_ev_proj FOREIGN KEY (project_id) REFERENCES projects(project_id),
    CONSTRAINT fk_ev_st   FOREIGN KEY (station_id) REFERENCES ev_stations(station_id),
    INDEX ix_ev_proj_start (project_id, session_start)
);

-- ---------- regulatory + calculated ----------
CREATE TABLE regulatory_reports (
    report_id                 VARCHAR(6) PRIMARY KEY,
    project_id                VARCHAR(5) NOT NULL,
    compliance_year           SMALLINT NOT NULL,
    reporting_period          CHAR(7) NOT NULL,
    client_estimated_credits  DECIMAL(12,2),
    submission_deadline       DATE NOT NULL,
    submitted_date            DATE NULL,
    verification_status       VARCHAR(15),
    supporting_documentation  VARCHAR(60),
    days_late                 INT NULL,
    CONSTRAINT fk_rr_proj FOREIGN KEY (project_id) REFERENCES projects(project_id),
    CONSTRAINT fk_rr_year FOREIGN KEY (compliance_year) REFERENCES cfr_reference_parameters(compliance_year),
    UNIQUE KEY uq_rr (project_id, reporting_period)
);

CREATE TABLE credit_calculations (
    calc_id                 INT AUTO_INCREMENT PRIMARY KEY,
    source_record_id        VARCHAR(12) NOT NULL,
    project_id              VARCHAR(5) NOT NULL,
    activity_date           DATE NOT NULL,
    credit_pathway          VARCHAR(12) NOT NULL,
    quantity                DECIMAL(14,3),
    quantity_unit           VARCHAR(25),
    energy_mj               DECIMAL(16,1),
    ci_fuel_gco2e_mj        DECIMAL(8,2),
    ci_reference_gco2e_mj   DECIMAL(8,2),
    eer                     DECIMAL(4,2),
    ci_diff                 DECIMAL(8,2),
    credits_base_t          DECIMAL(12,4),
    credits_eer_scenario_t  DECIMAL(12,4),
    credit_eligible         BOOLEAN NOT NULL,
    credit_status           VARCHAR(30),
    quarter                 CHAR(2),
    month                   CHAR(7),
    CONSTRAINT fk_cc_proj FOREIGN KEY (project_id) REFERENCES projects(project_id),
    UNIQUE KEY uq_cc_src (source_record_id),
    INDEX ix_cc_proj_q (project_id, quarter)
);

CREATE TABLE dq_issues (
    issue_id         INT AUTO_INCREMENT PRIMARY KEY,
    source_table     VARCHAR(30),
    record_id        VARCHAR(20),
    column_name      VARCHAR(40),
    issue_type       VARCHAR(40),
    severity         VARCHAR(8),
    action_taken     VARCHAR(120),
    original_value   VARCHAR(40),
    corrected_value  VARCHAR(40),
    INDEX ix_dq_type (issue_type)
);
