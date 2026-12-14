-- =====================================================
-- Project: HealthLens
-- Component: AWS S3 External Stage
-- Environment: Personal Development
-- =====================================================


-- 1. Configure session context

USE ROLE SYSADMIN;

USE WAREHOUSE HEALTHLENS_WH;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;


-- 2. Create external S3 stage

CREATE STAGE IF NOT EXISTS HEALTHLENS_DB.RAW.HEALTHLENS_S3_STAGE
    URL = 's3://healthlens-snowflake-data-saiteja/incremental/'
    STORAGE_INTEGRATION = HEALTHLENS_S3_INTEGRATION
    FILE_FORMAT = (
        FORMAT_NAME = 'HEALTHLENS_DB.RAW.SYNTHEA_CSV_FORMAT'
    )
    COMMENT = 'External S3 stage for HealthLens incremental ingestion';


-- 3. Verify external stage configuration

DESC STAGE HEALTHLENS_DB.RAW.HEALTHLENS_S3_STAGE;


-- 4. Verify stage inventory

SHOW STAGES IN SCHEMA HEALTHLENS_DB.RAW;


-- 5. Verify S3 connectivity

LIST @HEALTHLENS_DB.RAW.HEALTHLENS_S3_STAGE;


-- 6. Verify patient folder access

LIST @HEALTHLENS_DB.RAW.HEALTHLENS_S3_STAGE/patients/;