-- =====================================================
-- Project: HealthLens
-- Component: Patient Data Reconciliation
-- Source: Synthea April 2020
-- Description:
--   Validates patient ingestion completeness,
--   primary key integrity and source data quality.
-- =====================================================


-- 1. Configure session context

USE ROLE SYSADMIN;

USE WAREHOUSE HEALTHLENS_WH;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;


-- 2. Source-to-target count reconciliation

SELECT
    1171 AS EXPECTED_SOURCE_COUNT,
    COUNT(*) AS ACTUAL_TARGET_COUNT,
    COUNT(*) - 1171 AS COUNT_DIFFERENCE,
    CASE
        WHEN COUNT(*) = 1171 THEN 'PASS'
        ELSE 'FAIL'
    END AS RECONCILIATION_STATUS
FROM HEALTHLENS_DB.RAW.PATIENTS;


-- 3. Primary key integrity validation

WITH KEY_METRICS AS (
    SELECT
        COUNT(*) AS TOTAL_RECORDS,

        COUNT(
            DISTINCT NULLIF(TRIM(ID), '')
        ) AS UNIQUE_PATIENT_IDS,

        COALESCE(
            COUNT_IF(
                ID IS NULL OR TRIM(ID) = ''
            ),
            0
        ) AS MISSING_PATIENT_IDS,

        COUNT(NULLIF(TRIM(ID), ''))
            - COUNT(
                DISTINCT NULLIF(TRIM(ID), '')
            ) AS DUPLICATE_PATIENT_IDS

    FROM HEALTHLENS_DB.RAW.PATIENTS
)

SELECT
    *,
    CASE
        WHEN MISSING_PATIENT_IDS = 0
            AND DUPLICATE_PATIENT_IDS = 0
            AND TOTAL_RECORDS > 0
        THEN 'PASS'
        ELSE 'FAIL'
    END AS PRIMARY_KEY_STATUS
FROM KEY_METRICS;


-- 4. Identify duplicate patient IDs

SELECT
    TRIM(ID) AS PATIENT_ID,
    COUNT(*) AS RECORD_COUNT
FROM HEALTHLENS_DB.RAW.PATIENTS
WHERE NULLIF(TRIM(ID), '') IS NOT NULL
GROUP BY TRIM(ID)
HAVING COUNT(*) > 1;


-- 5. Validate birthdate conversions

SELECT
    COUNT(*) AS TOTAL_RECORDS,

    COALESCE(
        COUNT_IF(
            NULLIF(TRIM(BIRTHDATE), '') IS NULL
        ),
        0
    ) AS MISSING_BIRTHDATES,

    COALESCE(
        COUNT_IF(
            NULLIF(TRIM(BIRTHDATE), '') IS NOT NULL
            AND TRY_TO_DATE(
                BIRTHDATE, 'YYYY-MM-DD'
            ) IS NULL
        ),
        0
    ) AS INVALID_BIRTHDATES

FROM HEALTHLENS_DB.RAW.PATIENTS;


-- 6. Preview selected patient attributes

SELECT
    ID,
    BIRTHDATE,
    GENDER,
    STATE,
    ZIP,
    HEALTHCARE_EXPENSES,
    HEALTHCARE_COVERAGE
FROM HEALTHLENS_DB.RAW.PATIENTS
LIMIT 10;


-- 7. Patient demographic distribution

SELECT
    GENDER,
    COUNT(*) AS PATIENT_COUNT
FROM HEALTHLENS_DB.RAW.PATIENTS
GROUP BY GENDER
ORDER BY PATIENT_COUNT DESC;


-- 8. Patient geographic distribution

SELECT
    STATE,
    COUNT(*) AS PATIENT_COUNT
FROM HEALTHLENS_DB.RAW.PATIENTS
GROUP BY STATE
ORDER BY PATIENT_COUNT DESC;