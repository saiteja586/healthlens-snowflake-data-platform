-- =====================================================
-- Project: HealthLens
-- Component: Ingestion Monitoring
-- =====================================================

USE ROLE SYSADMIN;

USE WAREHOUSE HEALTHLENS_WH;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;


-- Inspect recent patient ingestion history

SELECT
    FILE_NAME,
    STAGE_LOCATION,
    LAST_LOAD_TIME,
    ROW_COUNT,
    ROW_PARSED,
    ERROR_COUNT,
    STATUS
FROM TABLE(
    HEALTHLENS_DB.INFORMATION_SCHEMA.COPY_HISTORY(
        TABLE_NAME => 'RAW.PATIENTS',
        START_TIME => DATEADD(
            'DAY',
            -7,
            CURRENT_TIMESTAMP()
        )
    )
)
ORDER BY LAST_LOAD_TIME DESC;