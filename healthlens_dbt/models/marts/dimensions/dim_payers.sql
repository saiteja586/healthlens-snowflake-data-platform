-- Project: HealthLens
-- Model: dim_payers
-- Grain: One record per insurance payer

{{ config(materialized='table') }}

SELECT
    MD5(PAYER_ID) AS PAYER_KEY,
    PAYER_ID,
    PAYER_NAME,
    CITY,
    STATE_HEADQUARTERED,
    ZIP

FROM {{ ref('stg_payers') }}