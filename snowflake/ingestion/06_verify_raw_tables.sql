-- =====================================================
-- Project: HealthLens
-- Component: Raw Table Verification
-- Environment: Personal Development
-- Description:
--   Verify raw table inventory, column counts,
--   lineage metadata and initial record counts.
-- =====================================================


-- 1. Configure session context

USE ROLE SYSADMIN;

USE WAREHOUSE HEALTHLENS_WH;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;


-- =====================================================
-- 2. Verify raw table inventory
-- =====================================================

SHOW TABLES IN SCHEMA HEALTHLENS_DB.RAW;


-- =====================================================
-- 3. Verify expected column counts
-- =====================================================

WITH EXPECTED_TABLES AS
(
    SELECT
        COLUMN1::VARCHAR AS TABLE_NAME,
        COLUMN2::NUMBER AS EXPECTED_COLUMNS
    FROM VALUES
        ('PATIENTS', 29),
        ('ORGANIZATIONS', 15),
        ('PAYERS', 25),
        ('PROVIDERS', 16),
        ('ENCOUNTERS', 19),
        ('CONDITIONS', 10),
        ('PROCEDURES', 12),
        ('MEDICATIONS', 17),
        ('OBSERVATIONS', 12),
        ('ALLERGIES', 10),
        ('CAREPLANS', 13),
        ('DEVICES', 11),
        ('IMAGING_STUDIES', 14),
        ('IMMUNIZATIONS', 10),
        ('PAYER_TRANSITIONS', 9),
        ('SUPPLIES', 10)
),

ACTUAL_TABLES AS
(
    SELECT
        TABLE_NAME,
        COUNT(*) AS ACTUAL_COLUMNS
    FROM HEALTHLENS_DB.INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA = 'RAW'
    GROUP BY TABLE_NAME
)

SELECT
    E.TABLE_NAME,
    E.EXPECTED_COLUMNS,

    COALESCE(A.ACTUAL_COLUMNS, 0)
        AS ACTUAL_COLUMNS,

    COALESCE(A.ACTUAL_COLUMNS, 0)
        - E.EXPECTED_COLUMNS AS DIFFERENCE,

    CASE
        WHEN A.ACTUAL_COLUMNS = E.EXPECTED_COLUMNS
        THEN 'PASS'
        ELSE 'FAIL'
    END AS VALIDATION_STATUS

FROM EXPECTED_TABLES E

LEFT JOIN ACTUAL_TABLES A
    ON E.TABLE_NAME = A.TABLE_NAME

ORDER BY E.TABLE_NAME;


-- =====================================================
-- 4. Inspect lineage column definitions
-- =====================================================

SELECT
    TABLE_NAME,
    COLUMN_NAME,
    DATA_TYPE,
    IS_NULLABLE,
    ORDINAL_POSITION

FROM HEALTHLENS_DB.INFORMATION_SCHEMA.COLUMNS

WHERE TABLE_SCHEMA = 'RAW'
  AND COLUMN_NAME IN
  (
      'INGEST_SOURCE_FILE',
      'INGEST_FILE_ROW_NUMBER',
      'INGEST_TIMESTAMP',
      'INGEST_RUN_ID'
  )

ORDER BY
    TABLE_NAME,
    ORDINAL_POSITION;


-- =====================================================
-- 5. Verify lineage column counts
-- =====================================================

SELECT
    TABLE_NAME,
    COUNT(*) AS LINEAGE_COLUMN_COUNT,

    CASE
        WHEN COUNT(*) = 4 THEN 'PASS'
        ELSE 'FAIL'
    END AS LINEAGE_STATUS

FROM HEALTHLENS_DB.INFORMATION_SCHEMA.COLUMNS

WHERE TABLE_SCHEMA = 'RAW'
  AND COLUMN_NAME IN
  (
      'INGEST_SOURCE_FILE',
      'INGEST_FILE_ROW_NUMBER',
      'INGEST_TIMESTAMP',
      'INGEST_RUN_ID'
  )

GROUP BY TABLE_NAME

ORDER BY TABLE_NAME;


-- =====================================================
-- 6. Verify initial raw table record counts
-- =====================================================

SELECT 'PATIENTS' AS TABLE_NAME,
       COUNT(*) AS RECORD_COUNT
FROM HEALTHLENS_DB.RAW.PATIENTS

UNION ALL

SELECT 'ORGANIZATIONS', COUNT(*)
FROM HEALTHLENS_DB.RAW.ORGANIZATIONS

UNION ALL

SELECT 'PAYERS', COUNT(*)
FROM HEALTHLENS_DB.RAW.PAYERS

UNION ALL

SELECT 'PROVIDERS', COUNT(*)
FROM HEALTHLENS_DB.RAW.PROVIDERS

UNION ALL

SELECT 'ENCOUNTERS', COUNT(*)
FROM HEALTHLENS_DB.RAW.ENCOUNTERS

UNION ALL

SELECT 'CONDITIONS', COUNT(*)
FROM HEALTHLENS_DB.RAW.CONDITIONS

UNION ALL

SELECT 'PROCEDURES', COUNT(*)
FROM HEALTHLENS_DB.RAW.PROCEDURES

UNION ALL

SELECT 'MEDICATIONS', COUNT(*)
FROM HEALTHLENS_DB.RAW.MEDICATIONS

UNION ALL

SELECT 'OBSERVATIONS', COUNT(*)
FROM HEALTHLENS_DB.RAW.OBSERVATIONS

UNION ALL

SELECT 'ALLERGIES', COUNT(*)
FROM HEALTHLENS_DB.RAW.ALLERGIES

UNION ALL

SELECT 'CAREPLANS', COUNT(*)
FROM HEALTHLENS_DB.RAW.CAREPLANS

UNION ALL

SELECT 'DEVICES', COUNT(*)
FROM HEALTHLENS_DB.RAW.DEVICES

UNION ALL

SELECT 'IMAGING_STUDIES', COUNT(*)
FROM HEALTHLENS_DB.RAW.IMAGING_STUDIES

UNION ALL

SELECT 'IMMUNIZATIONS', COUNT(*)
FROM HEALTHLENS_DB.RAW.IMMUNIZATIONS

UNION ALL

SELECT 'PAYER_TRANSITIONS', COUNT(*)
FROM HEALTHLENS_DB.RAW.PAYER_TRANSITIONS

UNION ALL

SELECT 'SUPPLIES', COUNT(*)
FROM HEALTHLENS_DB.RAW.SUPPLIES

ORDER BY TABLE_NAME;


-- =====================================================
-- 7. Verify patient baseline preservation
-- =====================================================

SELECT
    COUNT(*) AS TOTAL_RECORDS,

    COUNT(DISTINCT NULLIF(TRIM(ID), ''))
        AS UNIQUE_PATIENT_IDS,

    COALESCE(
        COUNT_IF(ID IS NULL OR TRIM(ID) = ''),
        0
    ) AS MISSING_PATIENT_IDS,

    COUNT(NULLIF(TRIM(ID), ''))
        - COUNT(DISTINCT NULLIF(TRIM(ID), ''))
        AS DUPLICATE_PATIENT_IDS,

    COUNT(INGEST_SOURCE_FILE)
        AS SOURCE_FILE_POPULATED,

    COUNT(INGEST_FILE_ROW_NUMBER)
        AS ROW_NUMBER_POPULATED,

    COUNT(INGEST_TIMESTAMP)
        AS TIMESTAMP_POPULATED,

    COUNT(INGEST_RUN_ID)
        AS RUN_ID_POPULATED

FROM HEALTHLENS_DB.RAW.PATIENTS;