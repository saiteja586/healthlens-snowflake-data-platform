-- Project: HealthLens
-- Model: mart_patient_summary
-- Grain: One record per patient

{{ config(materialized='table') }}

SELECT
    P.PATIENT_KEY,
    P.PATIENT_ID,
    P.GENDER,
    P.RACE,
    P.ETHNICITY,
    P.STATE,
    P.IS_ALIVE,
    P.RECORD_SOURCE,

    COUNT(F.ENCOUNTER_ID) AS TOTAL_ENCOUNTERS,

    SUM(
        CASE
            WHEN F.ENCOUNTER_CLASS = 'EMERGENCY'
            THEN 1 ELSE 0
        END
    ) AS EMERGENCY_ENCOUNTERS,

    SUM(
        CASE
            WHEN F.ENCOUNTER_CLASS = 'INPATIENT'
            THEN 1 ELSE 0
        END
    ) AS INPATIENT_ENCOUNTERS,

    COALESCE(
        SUM(F.TOTAL_CLAIM_COST), 0
    ) AS TOTAL_CLAIM_COST,

    COALESCE(
        SUM(F.PAYER_COVERAGE), 0
    ) AS TOTAL_PAYER_COVERAGE,

    COALESCE(
        SUM(F.UNCOVERED_COST), 0
    ) AS TOTAL_UNCOVERED_COST,

    MIN(F.ENCOUNTER_START) AS FIRST_ENCOUNTER,
    MAX(F.ENCOUNTER_START) AS LAST_ENCOUNTER

FROM {{ ref('dim_patients') }} P

LEFT JOIN {{ ref('fct_encounters') }} F
    ON P.PATIENT_KEY = F.PATIENT_KEY

GROUP BY ALL