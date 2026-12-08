-- =====================================================
-- Project: HealthLens
-- Component: Historical Patient Data Ingestion
-- Source: Synthea April 2020
-- =====================================================

-- 1. Configure session context

USE ROLE SYSADMIN;

USE WAREHOUSE HEALTHLENS_WH;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;


-- 2. Verify staged source file

LIST @HEALTHLENS_DB.RAW.SYNTHEA_STAGE;


-- 3. Check target count before ingestion

SELECT COUNT(*) AS RECORDS_BEFORE_LOAD
FROM HEALTHLENS_DB.RAW.PATIENTS;


-- 4. Load staged patient data

COPY INTO HEALTHLENS_DB.RAW.PATIENTS
FROM @HEALTHLENS_DB.RAW.SYNTHEA_STAGE
FILES = ('patients.csv')
FILE_FORMAT = (
    FORMAT_NAME ='HEALTHLENS_DB.RAW.SYNTHEA_CSV_FORMAT'
)
ON_ERROR = 'ABORT_STATEMENT'
FORCE = FALSE
PURGE = FALSE;


-- 5. Check target count after ingestion

SELECT COUNT(*) AS RECORDS_AFTER_LOAD
FROM HEALTHLENS_DB.RAW.PATIENTS;