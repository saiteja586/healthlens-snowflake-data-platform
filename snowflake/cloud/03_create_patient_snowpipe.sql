-- =====================================================
-- Project: HealthLens
-- Component: Automated Patient Snowpipe Ingestion
-- Environment: Personal Development
-- =====================================================


-- 1. Configure session context

USE ROLE SYSADMIN;

USE WAREHOUSE HEALTHLENS_WH;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;


-- 2. Create incremental patient landing table

CREATE TABLE IF NOT EXISTS
    HEALTHLENS_DB.RAW.PATIENTS_INCREMENTAL
LIKE HEALTHLENS_DB.RAW.PATIENTS;


-- 3. Create automated patient ingestion pipe

CREATE PIPE IF NOT EXISTS
    HEALTHLENS_DB.RAW.HEALTHLENS_PATIENTS_PIPE

AUTO_INGEST = TRUE

COMMENT = 'Automated incremental patient ingestion from AWS S3'

AS

COPY INTO HEALTHLENS_DB.RAW.PATIENTS_INCREMENTAL
(
    ID,
    BIRTHDATE,
    DEATHDATE,
    SSN,
    DRIVERS,
    PASSPORT,
    PREFIX,
    FIRST,
    LAST,
    SUFFIX,
    MAIDEN,
    MARITAL,
    RACE,
    ETHNICITY,
    GENDER,
    BIRTHPLACE,
    ADDRESS,
    CITY,
    STATE,
    COUNTY,
    ZIP,
    LAT,
    LON,
    HEALTHCARE_EXPENSES,
    HEALTHCARE_COVERAGE,
    INGEST_SOURCE_FILE,
    INGEST_FILE_ROW_NUMBER,
    INGEST_TIMESTAMP
)

FROM
(
    SELECT
        t.$1,
        t.$2,
        t.$3,
        t.$4,
        t.$5,
        t.$6,
        t.$7,
        t.$8,
        t.$9,
        t.$10,
        t.$11,
        t.$12,
        t.$13,
        t.$14,
        t.$15,
        t.$16,
        t.$17,
        t.$18,
        t.$19,
        t.$20,
        t.$21,
        t.$22,
        t.$23,
        t.$24,
        t.$25,
        METADATA$FILENAME,
        METADATA$FILE_ROW_NUMBER,
        METADATA$START_SCAN_TIME

    FROM
        @HEALTHLENS_DB.RAW.HEALTHLENS_S3_STAGE/patients/ t
)

FILE_FORMAT = (
    FORMAT_NAME = 'HEALTHLENS_DB.RAW.SYNTHEA_CSV_FORMAT'
)

PATTERN = '.*[.]csv$'

ON_ERROR = 'SKIP_FILE';


-- 4. Verify pipe configuration

SHOW PIPES IN SCHEMA HEALTHLENS_DB.RAW;


-- 5. Inspect patient pipe

DESC PIPE HEALTHLENS_DB.RAW.HEALTHLENS_PATIENTS_PIPE;


-- 6. Verify pipe execution status

SELECT SYSTEM$PIPE_STATUS(
    'HEALTHLENS_DB.RAW.HEALTHLENS_PATIENTS_PIPE'
);


-- 7. Verify initial incremental table count

SELECT COUNT(*) AS TOTAL_INCREMENTAL_PATIENTS
FROM HEALTHLENS_DB.RAW.PATIENTS_INCREMENTAL;