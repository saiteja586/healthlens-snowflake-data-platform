-- =====================================================
-- Project: HealthLens
-- Component: Historical Patient Data Ingestion
-- Source: Synthea April 2020
-- Description:
--   Bootstrap-only patient ingestion with explicit
--   source column mapping and duplicate-load protection.
-- =====================================================


-- 1. Configure session context

USE ROLE SYSADMIN;

USE WAREHOUSE HEALTHLENS_WH;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA RAW;


-- 2. Verify staged source file

LIST @HEALTHLENS_DB.RAW.SYNTHEA_STAGE;


-- 3. Check target count before ingestion

SELECT COUNT(*) AS RECORDS_BEFORE_LOAD
FROM HEALTHLENS_DB.RAW.PATIENTS;


-- 4. Load patient data only when the target is empty

EXECUTE IMMEDIATE
$$
DECLARE
    existing_count NUMBER;

BEGIN

    SELECT COUNT(*)
    INTO :existing_count
    FROM HEALTHLENS_DB.RAW.PATIENTS;

    IF (existing_count = 0) THEN

        COPY INTO HEALTHLENS_DB.RAW.PATIENTS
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
            HEALTHCARE_COVERAGE
        )
        FROM
        (
            SELECT
                $1,  $2,  $3,  $4,  $5,
                $6,  $7,  $8,  $9,  $10,
                $11, $12, $13, $14, $15,
                $16, $17, $18, $19, $20,
                $21, $22, $23, $24, $25

            FROM @HEALTHLENS_DB.RAW.SYNTHEA_STAGE
        )

        FILES = ('patients.csv')

        FILE_FORMAT = (
            FORMAT_NAME =
                'HEALTHLENS_DB.RAW.SYNTHEA_CSV_FORMAT'
        )

        ON_ERROR = 'ABORT_STATEMENT'
        FORCE = FALSE
        PURGE = FALSE;

        RETURN 'Bootstrap COPY executed. Verify record count.';

    ELSE

        RETURN 'SKIPPED: Existing patient records detected.';

    END IF;

END;
$$;


-- 5. Check target count after ingestion

SELECT COUNT(*) AS RECORDS_AFTER_LOAD
FROM HEALTHLENS_DB.RAW.PATIENTS;