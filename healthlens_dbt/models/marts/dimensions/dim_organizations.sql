-- Project: HealthLens
-- Model: dim_organizations
-- Grain: One record per healthcare organization

{{ config(materialized='table') }}

SELECT
    MD5(ORGANIZATION_ID) AS ORGANIZATION_KEY,
    ORGANIZATION_ID,
    ORGANIZATION_NAME,
    CITY,
    STATE,
    ZIP,
    LATITUDE,
    LONGITUDE

FROM {{ ref('stg_organizations') }}