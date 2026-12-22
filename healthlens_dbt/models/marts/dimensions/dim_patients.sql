-- =====================================================
-- Project: HealthLens
-- Model: dim_patients
-- Grain: One record per patient
-- =====================================================

{{ config(materialized='table') }}

SELECT
    MD5(PATIENT_ID) AS PATIENT_KEY,

    PATIENT_ID,
    BIRTH_DATE,
    DEATH_DATE,
    GENDER,
    RACE,
    ETHNICITY,
    CITY,
    STATE,
    ZIP,
    IS_ALIVE,
    RECORD_SOURCE

FROM {{ ref('stg_patients') }}