-- =====================================================
-- Project: HealthLens
-- Component: FHIR JSON Ingestion
-- Environment: Personal Development
-- =====================================================


-- 1. Configure session context

USE ROLE SYSADMIN;

USE WAREHOUSE HEALTHLENS_WH;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;


-- 2. Create JSON file format

CREATE FILE FORMAT IF NOT EXISTS
    HEALTHLENS_DB.RAW.FHIR_JSON_FORMAT

    TYPE = JSON
    COMPRESSION = AUTO
    STRIP_OUTER_ARRAY = FALSE

    COMMENT = 'FHIR healthcare JSON file format';


-- 3. Create FHIR raw landing table

CREATE TABLE IF NOT EXISTS
    HEALTHLENS_DB.RAW.FHIR_BUNDLES
(
    PAYLOAD VARIANT,
    INGEST_SOURCE_FILE VARCHAR,
    INGEST_FILE_ROW_NUMBER NUMBER(38,0),
    INGEST_TIMESTAMP TIMESTAMP_LTZ
);


-- 4. Create FHIR Snowpipe

CREATE PIPE IF NOT EXISTS
    HEALTHLENS_DB.RAW.HEALTHLENS_FHIR_PIPE

AUTO_INGEST = TRUE

COMMENT = 'Automated FHIR JSON ingestion from AWS S3'

AS

COPY INTO HEALTHLENS_DB.RAW.FHIR_BUNDLES
(
    PAYLOAD,
    INGEST_SOURCE_FILE,
    INGEST_FILE_ROW_NUMBER,
    INGEST_TIMESTAMP
)

FROM
(
    SELECT
        t.$1,
        METADATA$FILENAME,
        METADATA$FILE_ROW_NUMBER,
        METADATA$START_SCAN_TIME

    FROM
        @HEALTHLENS_DB.RAW.HEALTHLENS_S3_STAGE/fhir/ t
)

FILE_FORMAT = (
    FORMAT_NAME = 'HEALTHLENS_DB.RAW.FHIR_JSON_FORMAT'
)

PATTERN = '.*[.]json$'

ON_ERROR = 'SKIP_FILE';


-- 5. Verify FHIR pipe configuration

SHOW PIPES IN SCHEMA HEALTHLENS_DB.RAW;


-- 6. Verify pipe status

SELECT SYSTEM$PIPE_STATUS(
    'HEALTHLENS_DB.RAW.HEALTHLENS_FHIR_PIPE'
);


-- 7. Verify initial FHIR record count

SELECT COUNT(*) AS TOTAL_FHIR_BUNDLES
FROM HEALTHLENS_DB.RAW.FHIR_BUNDLES;


-- 8. Create relational view from nested JSON

CREATE VIEW IF NOT EXISTS
    HEALTHLENS_DB.STAGING.V_FHIR_PATIENTS

AS

SELECT
    B.PAYLOAD:id::VARCHAR AS BUNDLE_ID,

    E.VALUE:resource:id::VARCHAR
        AS PATIENT_ID,

    E.VALUE:resource:name[0]:given[0]::VARCHAR
        AS FIRST_NAME,

    E.VALUE:resource:name[0]:family::VARCHAR
        AS LAST_NAME,

    E.VALUE:resource:gender::VARCHAR
        AS GENDER,

    TRY_TO_DATE(
        E.VALUE:resource:birthDate::VARCHAR,
        'YYYY-MM-DD'
    ) AS BIRTH_DATE,

    E.VALUE:resource:active::BOOLEAN
        AS IS_ACTIVE,

    E.VALUE:resource:address[0]:city::VARCHAR
        AS CITY,

    E.VALUE:resource:address[0]:state::VARCHAR
        AS STATE,

    B.INGEST_SOURCE_FILE,

    B.INGEST_TIMESTAMP

FROM HEALTHLENS_DB.RAW.FHIR_BUNDLES B,

LATERAL FLATTEN(
    INPUT => B.PAYLOAD:entry
) E

WHERE E.VALUE:resource:resourceType::VARCHAR
    = 'Patient';


-- 9. Verify extracted patient records

SELECT *
FROM HEALTHLENS_DB.STAGING.V_FHIR_PATIENTS
ORDER BY PATIENT_ID;