-- =====================================================
-- Project: HealthLens
-- Component: Warehouse Management
-- Description:
--   Check warehouse status and suspend idle compute.
-- =====================================================

USE ROLE SYSADMIN;

-- 1. Check warehouse status

SHOW WAREHOUSES LIKE 'HEALTHLENS_WH';


-- 2. Execute only if the warehouse is STARTED

-- ALTER WAREHOUSE HEALTHLENS_WH SUSPEND;


-- 3. Verify warehouse status

SHOW WAREHOUSES LIKE 'HEALTHLENS_WH';