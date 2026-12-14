-- =====================================================
-- Project: HealthLens
-- Component: AWS S3 Storage Integration
-- Environment: Personal Development
-- =====================================================


-- 1. Configure account administration role

USE ROLE ACCOUNTADMIN;


-- 2. Create AWS S3 storage integration

CREATE STORAGE INTEGRATION IF NOT EXISTS HEALTHLENS_S3_INTEGRATION
    TYPE = EXTERNAL_STAGE
    STORAGE_PROVIDER = 'S3'
    ENABLED = TRUE
    STORAGE_AWS_ROLE_ARN = '<YOUR_AWS_IAM_ROLE_ARN>'
    STORAGE_ALLOWED_LOCATIONS = (
        's3://healthlens-snowflake-data-saiteja/incremental/'
    )
    COMMENT = 'HealthLens AWS S3 incremental ingestion integration';


-- 3. Retrieve Snowflake IAM identity and external ID

DESC STORAGE INTEGRATION HEALTHLENS_S3_INTEGRATION;


-- 4. Grant integration access to project administrator

GRANT USAGE ON INTEGRATION HEALTHLENS_S3_INTEGRATION
TO ROLE SYSADMIN;


-- 5. Return to project administration role

USE ROLE SYSADMIN;