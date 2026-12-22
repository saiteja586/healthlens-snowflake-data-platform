-- Project: HealthLens
-- Model: mart_monthly_utilization
-- Grain: One record per month with encounters

{{ config(materialized='table') }}

SELECT
    DATE_TRUNC(
        'MONTH',
        D.CALENDAR_DATE
    )::DATE AS ENCOUNTER_MONTH,

    D.YEAR_NUMBER,
    D.MONTH_NUMBER,

    COUNT(F.ENCOUNTER_ID) AS TOTAL_ENCOUNTERS,

    COUNT(DISTINCT F.PATIENT_KEY)
        AS UNIQUE_PATIENTS,

    COUNT(DISTINCT F.PROVIDER_KEY)
        AS ACTIVE_PROVIDERS,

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

    SUM(F.TOTAL_CLAIM_COST) AS TOTAL_CLAIM_COST,
    SUM(F.PAYER_COVERAGE) AS TOTAL_PAYER_COVERAGE,
    SUM(F.UNCOVERED_COST) AS TOTAL_UNCOVERED_COST,

    ROUND(
        AVG(F.TOTAL_CLAIM_COST), 2
    ) AS AVG_COST_PER_ENCOUNTER

FROM {{ ref('fct_encounters') }} F

INNER JOIN {{ ref('dim_date') }} D
    ON F.DATE_KEY = D.DATE_KEY

GROUP BY ALL