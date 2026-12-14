-- =====================================================
-- Project: HealthLens
-- Component: Dynamic Tables
-- Environment: Personal Development
-- =====================================================


-- 1. Configure session context

USE ROLE SYSADMIN;
USE WAREHOUSE HEALTHLENS_WH;
USE DATABASE HEALTHLENS_DB;
USE SCHEMA STAGING;


-- =====================================================
-- 2. Create unified patient dynamic table
-- =====================================================

CREATE DYNAMIC TABLE IF NOT EXISTS
    HEALTHLENS_DB.STAGING.DT_PATIENTS_UNIFIED

TARGET_LAG = DOWNSTREAM

WAREHOUSE = HEALTHLENS_WH

REFRESH_MODE = INCREMENTAL

INITIALIZE = ON_CREATE

AS

WITH COMBINED_PATIENTS AS
(
    -- Historical patient records

    SELECT
        TRIM(ID) AS PATIENT_ID,

        TRY_TO_DATE(BIRTHDATE, 'YYYY-MM-DD')
            AS BIRTH_DATE,

        TRY_TO_DATE(DEATHDATE, 'YYYY-MM-DD')
            AS DEATH_DATE,

        TRIM(FIRST) AS FIRST_NAME,
        TRIM(LAST) AS LAST_NAME,
        UPPER(TRIM(GENDER)) AS GENDER,
        RACE,
        ETHNICITY,
        CITY,
        STATE,
        ZIP,

        TRY_TO_DECIMAL(HEALTHCARE_EXPENSES, 18, 2)
            AS HEALTHCARE_EXPENSES,

        TRY_TO_DECIMAL(HEALTHCARE_COVERAGE, 18, 2)
            AS HEALTHCARE_COVERAGE,

        INGEST_TIMESTAMP,

        'HISTORICAL' AS RECORD_SOURCE,

        1 AS SOURCE_PRIORITY

    FROM HEALTHLENS_DB.RAW.PATIENTS

    WHERE NULLIF(TRIM(ID), '') IS NOT NULL

    UNION ALL

    -- Incrementally processed patient records

    SELECT
        PATIENT_ID,
        BIRTH_DATE,
        DEATH_DATE,
        FIRST_NAME,
        LAST_NAME,
        GENDER,
        RACE,
        ETHNICITY,
        CITY,
        STATE,
        ZIP,
        HEALTHCARE_EXPENSES,
        HEALTHCARE_COVERAGE,
        INGEST_TIMESTAMP,

        'INCREMENTAL' AS RECORD_SOURCE,

        2 AS SOURCE_PRIORITY

    FROM HEALTHLENS_DB.STAGING.PATIENTS_INCREMENTAL
)

SELECT
    PATIENT_ID,
    BIRTH_DATE,
    DEATH_DATE,
    FIRST_NAME,
    LAST_NAME,
    GENDER,
    RACE,
    ETHNICITY,
    CITY,
    STATE,
    ZIP,
    HEALTHCARE_EXPENSES,
    HEALTHCARE_COVERAGE,

    HEALTHCARE_EXPENSES - HEALTHCARE_COVERAGE
        AS UNCOVERED_EXPENSES,

    INGEST_TIMESTAMP,
    RECORD_SOURCE

FROM COMBINED_PATIENTS

QUALIFY ROW_NUMBER() OVER
(
    PARTITION BY PATIENT_ID

    ORDER BY
        SOURCE_PRIORITY DESC,
        INGEST_TIMESTAMP DESC NULLS LAST
) = 1;


-- =====================================================
-- 3. Create downstream healthcare cost summary
-- =====================================================

CREATE DYNAMIC TABLE IF NOT EXISTS
    HEALTHLENS_DB.ANALYTICS.DT_PATIENT_COST_SUMMARY

TARGET_LAG = '30 minutes'

WAREHOUSE = HEALTHLENS_WH

REFRESH_MODE = INCREMENTAL

INITIALIZE = ON_CREATE

AS

SELECT
    STATE,
    GENDER,

    COUNT(*) AS TOTAL_PATIENTS,

    SUM(HEALTHCARE_EXPENSES)
        AS TOTAL_HEALTHCARE_EXPENSES,

    SUM(HEALTHCARE_COVERAGE)
        AS TOTAL_HEALTHCARE_COVERAGE,

    SUM(UNCOVERED_EXPENSES)
        AS TOTAL_UNCOVERED_EXPENSES,

    ROUND(AVG(HEALTHCARE_EXPENSES), 2)
        AS AVG_HEALTHCARE_EXPENSES

FROM HEALTHLENS_DB.STAGING.DT_PATIENTS_UNIFIED

GROUP BY
    STATE,
    GENDER;


-- =====================================================
-- 4. Verify dynamic table configuration
-- =====================================================

SHOW DYNAMIC TABLES IN DATABASE HEALTHLENS_DB;


-- =====================================================
-- 5. Verify unified patient population
-- =====================================================

SELECT
    RECORD_SOURCE,
    COUNT(*) AS TOTAL_PATIENTS
FROM HEALTHLENS_DB.STAGING.DT_PATIENTS_UNIFIED
GROUP BY RECORD_SOURCE
ORDER BY RECORD_SOURCE;


-- =====================================================
-- 6. Verify patient uniqueness
-- =====================================================

SELECT
    COUNT(*) AS TOTAL_RECORDS,

    COUNT(DISTINCT PATIENT_ID)
        AS UNIQUE_PATIENTS,

    COUNT(*) - COUNT(DISTINCT PATIENT_ID)
        AS DUPLICATE_PATIENTS

FROM HEALTHLENS_DB.STAGING.DT_PATIENTS_UNIFIED;


-- =====================================================
-- 7. Verify incremental patient cost calculations
-- =====================================================

SELECT
    PATIENT_ID,
    FIRST_NAME,
    HEALTHCARE_EXPENSES,
    HEALTHCARE_COVERAGE,
    UNCOVERED_EXPENSES,
    RECORD_SOURCE

FROM HEALTHLENS_DB.STAGING.DT_PATIENTS_UNIFIED

WHERE RECORD_SOURCE = 'INCREMENTAL'

ORDER BY PATIENT_ID;


-- =====================================================
-- 8. Verify downstream analytics
-- =====================================================

SELECT *
FROM HEALTHLENS_DB.ANALYTICS.DT_PATIENT_COST_SUMMARY
ORDER BY TOTAL_HEALTHCARE_EXPENSES DESC;


-- =====================================================
-- 9. Verify analytics population
-- =====================================================

SELECT SUM(TOTAL_PATIENTS) AS ANALYTICS_PATIENT_COUNT
FROM HEALTHLENS_DB.ANALYTICS.DT_PATIENT_COST_SUMMARY;