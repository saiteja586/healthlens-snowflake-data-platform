-- =====================================================
-- Project: HealthLens
-- Component: Snowflake Infrastructure
-- Environment: Personal Development
-- =====================================================

-- Step 1: Select the administrative role

USE ROLE SYSADMIN;


-- Step 2: Create the compute warehouse

CREATE WAREHOUSE IF NOT EXISTS HEALTHLENS_WH
WITH
    WAREHOUSE_TYPE = 'STANDARD'
    WAREHOUSE_SIZE = 'X-SMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE
    COMMENT = 'HealthLens development compute warehouse';


-- Step 3: Create the project database

CREATE DATABASE IF NOT EXISTS HEALTHLENS_DB
COMMENT = 'Independent healthcare data engineering platform';


-- Step 4: Create the raw data schema

CREATE SCHEMA IF NOT EXISTS HEALTHLENS_DB.RAW
COMMENT = 'Original source healthcare records';


-- Step 5: Create the staging schema

CREATE SCHEMA IF NOT EXISTS HEALTHLENS_DB.STAGING
COMMENT = 'Standardized and validated healthcare records';


-- Step 6: Create the analytics schema

CREATE SCHEMA IF NOT EXISTS HEALTHLENS_DB.ANALYTICS
COMMENT = 'Healthcare fact and dimension tables';


-- Step 7: Create the marts schema

CREATE SCHEMA IF NOT EXISTS HEALTHLENS_DB.MARTS
COMMENT = 'Business-specific healthcare analytics';


-- Step 8: Create the audit schema

CREATE SCHEMA IF NOT EXISTS HEALTHLENS_DB.AUDIT
COMMENT = 'Pipeline execution and data quality monitoring';


-- Step 9: Create the quarantine schema

CREATE SCHEMA IF NOT EXISTS HEALTHLENS_DB.QUARANTINE
COMMENT = 'Rejected records and processing errors';


-- Step 10: Verify the infrastructure

SHOW WAREHOUSES LIKE 'HEALTHLENS_WH';

SHOW DATABASES LIKE 'HEALTHLENS_DB';

SHOW SCHEMAS IN DATABASE HEALTHLENS_DB;