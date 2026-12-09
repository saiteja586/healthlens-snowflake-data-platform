-- =====================================================
-- Project: HealthLens
-- Component: Environment Verification
-- =====================================================

USE ROLE SYSADMIN;

USE WAREHOUSE HEALTHLENS_WH;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;

-- Verify session context

SELECT
    CURRENT_ROLE() AS ROLE_NAME,
    CURRENT_WAREHOUSE() AS WAREHOUSE_NAME,
    CURRENT_DATABASE() AS DATABASE_NAME,
    CURRENT_SCHEMA() AS SCHEMA_NAME,
    CURRENT_REGION() AS REGION_NAME;

-- Verify infrastructure

SHOW WAREHOUSES LIKE 'HEALTHLENS_WH';

SHOW DATABASES LIKE 'HEALTHLENS_DB';

SHOW SCHEMAS IN DATABASE HEALTHLENS_DB;