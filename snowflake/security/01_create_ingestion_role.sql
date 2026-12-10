-- =====================================================
-- Project: HealthLens
-- Component: Ingestion Role Configuration
-- Environment: Personal Development
-- Description:
--   Establish restricted permissions for automated
--   historical healthcare data ingestion.
-- =====================================================


-- 1. Select the security administration role

USE ROLE SECURITYADMIN;


-- 2. Check whether the ingestion role exists

SHOW ROLES LIKE 'HEALTHLENS_INGEST_ROLE';


-- 3. Create the dedicated ingestion role

CREATE ROLE IF NOT EXISTS HEALTHLENS_INGEST_ROLE
COMMENT = 'HealthLens automated ingestion role';


-- 4. Establish the role hierarchy

GRANT ROLE HEALTHLENS_INGEST_ROLE
TO ROLE SYSADMIN;


-- 5. Grant warehouse access

GRANT USAGE ON WAREHOUSE HEALTHLENS_WH
TO ROLE HEALTHLENS_INGEST_ROLE;


-- 6. Grant database access

GRANT USAGE ON DATABASE HEALTHLENS_DB
TO ROLE HEALTHLENS_INGEST_ROLE;


-- 7. Grant RAW schema access

GRANT USAGE ON SCHEMA HEALTHLENS_DB.RAW
TO ROLE HEALTHLENS_INGEST_ROLE;


-- 8. Grant CSV file format access

GRANT USAGE ON FILE FORMAT
    HEALTHLENS_DB.RAW.SYNTHEA_CSV_FORMAT
TO ROLE HEALTHLENS_INGEST_ROLE;


-- 9. Grant internal stage read access

GRANT READ ON STAGE
    HEALTHLENS_DB.RAW.SYNTHEA_STAGE
TO ROLE HEALTHLENS_INGEST_ROLE;


-- 10. Grant internal stage write access

GRANT WRITE ON STAGE
    HEALTHLENS_DB.RAW.SYNTHEA_STAGE
TO ROLE HEALTHLENS_INGEST_ROLE;


-- 11. Grant existing patient table access

GRANT SELECT, INSERT ON TABLE
    HEALTHLENS_DB.RAW.PATIENTS
TO ROLE HEALTHLENS_INGEST_ROLE;


-- 12. Verify role creation

SHOW ROLES LIKE 'HEALTHLENS_INGEST_ROLE';


-- 13. Verify assigned privileges

SHOW GRANTS TO ROLE HEALTHLENS_INGEST_ROLE;


-- 14. Verify role hierarchy

SHOW GRANTS OF ROLE HEALTHLENS_INGEST_ROLE;


-- 15. Return to the project administration role

USE ROLE SYSADMIN;