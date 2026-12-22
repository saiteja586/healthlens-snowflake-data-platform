-- Project: HealthLens
-- Model: mart_payer_performance
-- Grain: One record per insurance payer

{{ config(materialized='table') }}

SELECT
    P.PAYER_KEY,
    P.PAYER_ID,
    P.PAYER_NAME,

    COUNT(F.ENCOUNTER_ID) AS TOTAL_ENCOUNTERS,

    COUNT(DISTINCT F.PATIENT_KEY)
        AS UNIQUE_PATIENTS,

    COALESCE(
        SUM(F.TOTAL_CLAIM_COST), 0
    ) AS TOTAL_CLAIM_COST,

    COALESCE(
        SUM(F.PAYER_COVERAGE), 0
    ) AS TOTAL_PAYER_COVERAGE,

    COALESCE(
        SUM(F.UNCOVERED_COST), 0
    ) AS TOTAL_UNCOVERED_COST,

    ROUND(
        100.0 * SUM(F.PAYER_COVERAGE) /
        NULLIF(SUM(F.TOTAL_CLAIM_COST), 0),
        2
    ) AS COVERAGE_PERCENTAGE,

    ROUND(
        AVG(F.TOTAL_CLAIM_COST), 2
    ) AS AVG_COST_PER_ENCOUNTER

FROM {{ ref('dim_payers') }} P

LEFT JOIN {{ ref('fct_encounters') }} F
    ON P.PAYER_KEY = F.PAYER_KEY

GROUP BY ALL