-- Project: HealthLens
-- Model: dim_providers
-- Grain: One record per healthcare provider

{{ config(materialized='table') }}

SELECT
    MD5(PROVIDER_ID) AS PROVIDER_KEY,
    PROVIDER_ID,
    ORGANIZATION_ID,
    PROVIDER_NAME,
    GENDER,
    SPECIALITY,
    CITY,
    STATE,
    ZIP,
    LATITUDE,
    LONGITUDE

FROM {{ ref('stg_providers') }}