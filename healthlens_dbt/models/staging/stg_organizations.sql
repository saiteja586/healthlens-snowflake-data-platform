-- Project: HealthLens
-- Model: stg_organizations

{{ config(materialized='view') }}

SELECT
    TRIM(ID) AS ORGANIZATION_ID,
    TRIM(NAME) AS ORGANIZATION_NAME,
    ADDRESS,
    CITY,
    STATE,
    ZIP,
    TRY_TO_DOUBLE(LAT) AS LATITUDE,
    TRY_TO_DOUBLE(LON) AS LONGITUDE,
    PHONE,
    TRY_TO_DECIMAL(REVENUE, 18, 2) AS REVENUE,
    TRY_TO_NUMBER(UTILIZATION) AS UTILIZATION,
    INGEST_TIMESTAMP,
    INGEST_SOURCE_FILE

FROM {{ source('healthlens_raw', 'organizations') }}