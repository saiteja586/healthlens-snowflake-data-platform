-- =====================================================
-- Project: HealthLens
-- Component: Snowflake Cost Controls
-- Environment: Personal Development
-- Description:
--   Configure warehouse-level credit monitoring
--   and disable unnecessary query acceleration.
-- =====================================================


-- 1. Select the administrative role

USE ROLE ACCOUNTADMIN;


-- 2. Check existing resource monitors

SHOW RESOURCE MONITORS;


-- 3. Check existing warehouse configuration

SHOW WAREHOUSES LIKE 'HEALTHLENS_WH';


-- 4. Create the project resource monitor

CREATE RESOURCE MONITOR IF NOT EXISTS HEALTHLENS_RM
WITH
    CREDIT_QUOTA = 20
    FREQUENCY = MONTHLY
    START_TIMESTAMP = IMMEDIATELY
    TRIGGERS
        ON 50 PERCENT DO NOTIFY
        ON 75 PERCENT DO NOTIFY
        ON 90 PERCENT DO SUSPEND
        ON 100 PERCENT DO SUSPEND_IMMEDIATE;


-- 5. Assign the resource monitor to the warehouse

ALTER WAREHOUSE HEALTHLENS_WH
SET RESOURCE_MONITOR = HEALTHLENS_RM;


-- 6. Disable query acceleration

ALTER WAREHOUSE HEALTHLENS_WH
SET ENABLE_QUERY_ACCELERATION = FALSE;


-- 7. Preserve warehouse cost-saving settings

ALTER WAREHOUSE HEALTHLENS_WH
SET
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE;


-- 8. Verify resource monitor configuration

SHOW RESOURCE MONITORS LIKE 'HEALTHLENS_RM';


-- 9. Verify updated warehouse configuration

SHOW WAREHOUSES LIKE 'HEALTHLENS_WH';


-- 10. Return to the project development role

USE ROLE SYSADMIN;