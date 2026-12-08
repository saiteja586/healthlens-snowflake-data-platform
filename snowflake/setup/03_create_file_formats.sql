-- =====================================================
-- Project: HealthLens
-- Component: CSV File Format
-- Source: Synthea Healthcare Data
-- =====================================================

USE ROLE SYSADMIN;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;

-- Create reusable CSV file format

CREATE FILE FORMAT IF NOT EXISTS
    HEALTHLENS_DB.RAW.SYNTHEA_CSV_FORMAT
    TYPE = CSV
    COMPRESSION = AUTO
    FIELD_DELIMITER = ','
    SKIP_HEADER = 1
    FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    EMPTY_FIELD_AS_NULL = TRUE
    NULL_IF = ('')
    TRIM_SPACE = FALSE
    ESCAPE_UNENCLOSED_FIELD = NONE
    ERROR_ON_COLUMN_COUNT_MISMATCH = TRUE
    SKIP_BLANK_LINES = TRUE
    ENCODING = 'UTF8'
    COMMENT = 'Synthea healthcare CSV ingestion format';

-- Verify file format

SHOW FILE FORMATS IN SCHEMA HEALTHLENS_DB.RAW;

DESCRIBE FILE FORMAT
    HEALTHLENS_DB.RAW.SYNTHEA_CSV_FORMAT;