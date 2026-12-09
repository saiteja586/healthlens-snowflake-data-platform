-- =====================================================
-- Project: HealthLens
-- Component: Internal Stage
-- =====================================================

USE ROLE SYSADMIN;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;

-- Create named internal stage

CREATE STAGE IF NOT EXISTS
    HEALTHLENS_DB.RAW.SYNTHEA_STAGE
    FILE_FORMAT = (
        FORMAT_NAME =
        'HEALTHLENS_DB.RAW.SYNTHEA_CSV_FORMAT'
    )
    COMMENT = 'Landing area for Synthea healthcare files';

-- Verify internal stage

SHOW STAGES IN SCHEMA HEALTHLENS_DB.RAW;

DESCRIBE STAGE HEALTHLENS_DB.RAW.SYNTHEA_STAGE;

-- List staged files

LIST @HEALTHLENS_DB.RAW.SYNTHEA_STAGE;