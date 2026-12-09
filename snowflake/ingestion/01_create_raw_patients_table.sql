-- =====================================================
-- Project: HealthLens
-- Component: Raw Patients Table
-- Source: Synthea April 2020 CSV Dataset
-- =====================================================

USE ROLE SYSADMIN;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;

CREATE TABLE IF NOT EXISTS
    HEALTHLENS_DB.RAW.PATIENTS
(
    ID                      VARCHAR,
    BIRTHDATE               VARCHAR,
    DEATHDATE               VARCHAR,
    SSN                     VARCHAR,
    DRIVERS                 VARCHAR,
    PASSPORT                VARCHAR,
    PREFIX                  VARCHAR,
    FIRST                   VARCHAR,
    LAST                    VARCHAR,
    SUFFIX                  VARCHAR,
    MAIDEN                  VARCHAR,
    MARITAL                 VARCHAR,
    RACE                    VARCHAR,
    ETHNICITY               VARCHAR,
    GENDER                  VARCHAR,
    BIRTHPLACE              VARCHAR,
    ADDRESS                 VARCHAR,
    CITY                    VARCHAR,
    STATE                   VARCHAR,
    COUNTY                  VARCHAR,
    ZIP                     VARCHAR,
    LAT                     VARCHAR,
    LON                     VARCHAR,
    HEALTHCARE_EXPENSES     VARCHAR,
    HEALTHCARE_COVERAGE     VARCHAR
)
COMMENT = 'Raw Synthea synthetic patient records';

-- Verify table creation

DESCRIBE TABLE HEALTHLENS_DB.RAW.PATIENTS;

SHOW TABLES LIKE 'PATIENTS'
    IN SCHEMA HEALTHLENS_DB.RAW;