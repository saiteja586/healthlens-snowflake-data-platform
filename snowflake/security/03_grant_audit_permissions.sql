-- =====================================================
-- Project: HealthLens
-- Component: Audit Schema Permissions
-- Environment: Personal Development
-- Description:
--   Grant the dedicated ingestion role restricted
--   access to persistent audit tables.
-- =====================================================


-- 1. Select the security administration role

USE ROLE SECURITYADMIN;


-- 2. Grant AUDIT schema access

GRANT USAGE ON SCHEMA HEALTHLENS_DB.AUDIT
TO ROLE HEALTHLENS_INGEST_ROLE;


-- 3. Grant pipeline execution tracking permissions

GRANT SELECT, INSERT, UPDATE ON TABLE
    HEALTHLENS_DB.AUDIT.INGESTION_RUNS
TO ROLE HEALTHLENS_INGEST_ROLE;


-- 4. Grant dataset execution tracking permissions

GRANT SELECT, INSERT, UPDATE ON TABLE
    HEALTHLENS_DB.AUDIT.INGESTION_DETAILS
TO ROLE HEALTHLENS_INGEST_ROLE;


-- 5. Grant data quality logging permissions

GRANT SELECT, INSERT ON TABLE
    HEALTHLENS_DB.AUDIT.DATA_QUALITY_RESULTS
TO ROLE HEALTHLENS_INGEST_ROLE;


-- 6. Verify ingestion role privileges

SHOW GRANTS TO ROLE HEALTHLENS_INGEST_ROLE;


-- 7. Return to project administration

USE ROLE SYSADMIN;