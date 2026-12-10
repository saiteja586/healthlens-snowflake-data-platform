-- =====================================================
-- Project: HealthLens
-- Component: Persistent Ingestion Audit Tables
-- Environment: Personal Development
-- Description:
--   Track pipeline executions, individual dataset loads,
--   reconciliation results and data quality validations.
-- =====================================================


-- 1. Configure session context

USE ROLE SYSADMIN;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA AUDIT;


-- =====================================================
-- 2. Pipeline-level execution tracking
-- =====================================================

CREATE TABLE IF NOT EXISTS HEALTHLENS_DB.AUDIT.INGESTION_RUNS
(
    RUN_ID                  VARCHAR(36) NOT NULL,
    PIPELINE_NAME           VARCHAR(100) NOT NULL,
    DATASET_VERSION         VARCHAR(100) NOT NULL,

    START_TIME              TIMESTAMP_LTZ NOT NULL
                            DEFAULT CURRENT_TIMESTAMP(),

    END_TIME                TIMESTAMP_LTZ,

    STATUS                  VARCHAR(30) NOT NULL,

    TOTAL_DATASETS          NUMBER(38,0) DEFAULT 0,
    SUCCESSFUL_DATASETS     NUMBER(38,0) DEFAULT 0,
    FAILED_DATASETS         NUMBER(38,0) DEFAULT 0,
    SKIPPED_DATASETS        NUMBER(38,0) DEFAULT 0,
    EMPTY_DATASETS          NUMBER(38,0) DEFAULT 0,

    TOTAL_SOURCE_RECORDS    NUMBER(38,0),
    TOTAL_TARGET_RECORDS    NUMBER(38,0),
    TOTAL_RECORDS_LOADED    NUMBER(38,0),

    ERROR_MESSAGE           VARCHAR,

    CREATED_AT              TIMESTAMP_LTZ NOT NULL
                            DEFAULT CURRENT_TIMESTAMP(),

    UPDATED_AT              TIMESTAMP_LTZ NOT NULL
                            DEFAULT CURRENT_TIMESTAMP(),

    CONSTRAINT PK_INGESTION_RUNS
        PRIMARY KEY (RUN_ID)
)
COMMENT = 'Pipeline-level historical ingestion execution tracking';


-- =====================================================
-- 3. Dataset-level ingestion tracking
-- =====================================================

CREATE TABLE IF NOT EXISTS HEALTHLENS_DB.AUDIT.INGESTION_DETAILS
(
    DETAIL_ID               VARCHAR(36) NOT NULL,
    RUN_ID                  VARCHAR(36) NOT NULL,

    LOAD_ORDER              NUMBER(38,0),
    SOURCE_FILE             VARCHAR NOT NULL,
    SOURCE_FILE_SIZE        NUMBER(38,0),
    SOURCE_FILE_SHA256      VARCHAR(64),
    STAGE_FILE              VARCHAR,

    TARGET_DATABASE         VARCHAR(100) NOT NULL,
    TARGET_SCHEMA           VARCHAR(100) NOT NULL,
    TARGET_TABLE            VARCHAR(100) NOT NULL,

    SOURCE_RECORD_COUNT     NUMBER(38,0),
    TARGET_COUNT_BEFORE     NUMBER(38,0),
    ROWS_PARSED             NUMBER(38,0),
    ROWS_LOADED             NUMBER(38,0),
    TARGET_COUNT_AFTER      NUMBER(38,0),
    COUNT_DIFFERENCE        NUMBER(38,0),

    ERROR_COUNT             NUMBER(38,0) DEFAULT 0,

    INGESTION_STATUS        VARCHAR(30) NOT NULL,
    RECONCILIATION_STATUS   VARCHAR(30),

    START_TIME              TIMESTAMP_LTZ NOT NULL
                            DEFAULT CURRENT_TIMESTAMP(),

    END_TIME                TIMESTAMP_LTZ,

    COPY_QUERY_ID           VARCHAR(100),
    ERROR_MESSAGE           VARCHAR,

    CREATED_AT              TIMESTAMP_LTZ NOT NULL
                            DEFAULT CURRENT_TIMESTAMP(),

    UPDATED_AT              TIMESTAMP_LTZ NOT NULL
                            DEFAULT CURRENT_TIMESTAMP(),

    CONSTRAINT PK_INGESTION_DETAILS
        PRIMARY KEY (DETAIL_ID),

    CONSTRAINT FK_INGESTION_DETAILS_RUN
        FOREIGN KEY (RUN_ID)
        REFERENCES HEALTHLENS_DB.AUDIT.INGESTION_RUNS
            (RUN_ID)
)
COMMENT = 'Dataset-level ingestion, lineage and reconciliation metrics';


-- =====================================================
-- 4. Individual data quality validation tracking
-- =====================================================

CREATE TABLE IF NOT EXISTS HEALTHLENS_DB.AUDIT.DATA_QUALITY_RESULTS
(
    VALIDATION_ID           VARCHAR(36) NOT NULL,
    RUN_ID                  VARCHAR(36) NOT NULL,
    DETAIL_ID               VARCHAR(36),

    TABLE_NAME              VARCHAR(100) NOT NULL,
    COLUMN_NAME             VARCHAR(100),

    CHECK_NAME              VARCHAR(200) NOT NULL,
    CHECK_TYPE              VARCHAR(50) NOT NULL,

    EXPECTED_VALUE          VARCHAR,
    ACTUAL_VALUE            VARCHAR,

    FAILED_RECORD_COUNT     NUMBER(38,0),

    STATUS                  VARCHAR(30) NOT NULL,
    VALIDATION_MESSAGE      VARCHAR,

    EXECUTED_AT             TIMESTAMP_LTZ NOT NULL
                            DEFAULT CURRENT_TIMESTAMP(),

    CONSTRAINT PK_DATA_QUALITY_RESULTS
        PRIMARY KEY (VALIDATION_ID),

    CONSTRAINT FK_DATA_QUALITY_RESULTS_RUN
        FOREIGN KEY (RUN_ID)
        REFERENCES HEALTHLENS_DB.AUDIT.INGESTION_RUNS
            (RUN_ID),

    CONSTRAINT FK_DATA_QUALITY_RESULTS_DETAIL
        FOREIGN KEY (DETAIL_ID)
        REFERENCES HEALTHLENS_DB.AUDIT.INGESTION_DETAILS
            (DETAIL_ID)
)
COMMENT = 'Persistent results of automated data quality checks';


-- =====================================================
-- 5. Verify audit table creation
-- =====================================================

SHOW TABLES IN SCHEMA HEALTHLENS_DB.AUDIT;


-- =====================================================
-- 6. Verify table definitions
-- =====================================================

DESCRIBE TABLE HEALTHLENS_DB.AUDIT.INGESTION_RUNS;

DESCRIBE TABLE HEALTHLENS_DB.AUDIT.INGESTION_DETAILS;

DESCRIBE TABLE HEALTHLENS_DB.AUDIT.DATA_QUALITY_RESULTS;

-- =====================================================
-- 7. Verify audit table record counts
-- =====================================================
-- Used to verify audit persistence and integration
-- test rollback behavior.
-- =====================================================

USE WAREHOUSE HEALTHLENS_WH;


-- Verify pipeline execution records

SELECT
    COUNT(*) AS TOTAL_RUNS
FROM HEALTHLENS_DB.AUDIT.INGESTION_RUNS;


-- Verify dataset execution records

SELECT
    COUNT(*) AS TOTAL_DETAILS
FROM HEALTHLENS_DB.AUDIT.INGESTION_DETAILS;


-- Verify data quality validation records

SELECT
    COUNT(*) AS TOTAL_VALIDATIONS
FROM HEALTHLENS_DB.AUDIT.DATA_QUALITY_RESULTS;