-- Project: HealthLens
-- Model: fct_encounters
-- Grain: One record per healthcare encounter

{{ config(materialized='table') }}

SELECT
    MD5(E.ENCOUNTER_ID) AS ENCOUNTER_KEY,

    E.ENCOUNTER_ID,

    P.PATIENT_KEY,
    PR.PROVIDER_KEY,
    O.ORGANIZATION_KEY,
    PY.PAYER_KEY,
    D.DATE_KEY,

    E.ENCOUNTER_START,
    E.ENCOUNTER_END,
    E.ENCOUNTER_CLASS,
    E.ENCOUNTER_CODE,
    E.ENCOUNTER_DESCRIPTION,

    DATEDIFF(
        MINUTE,
        E.ENCOUNTER_START,
        E.ENCOUNTER_END
    ) AS ENCOUNTER_DURATION_MINUTES,

    E.BASE_ENCOUNTER_COST,
    E.TOTAL_CLAIM_COST,
    E.PAYER_COVERAGE,

    E.TOTAL_CLAIM_COST - E.PAYER_COVERAGE
        AS UNCOVERED_COST,

    100.0 * E.PAYER_COVERAGE /
        NULLIF(E.TOTAL_CLAIM_COST, 0)
        AS COVERAGE_PERCENTAGE,

    E.REASON_CODE,
    E.REASON_DESCRIPTION,

    E.INGEST_TIMESTAMP,
    E.INGEST_SOURCE_FILE

FROM {{ ref('stg_encounters') }} E

LEFT JOIN {{ ref('dim_patients') }} P
    ON E.PATIENT_ID = P.PATIENT_ID

LEFT JOIN {{ ref('dim_providers') }} PR
    ON E.PROVIDER_ID = PR.PROVIDER_ID

LEFT JOIN {{ ref('dim_organizations') }} O
    ON E.ORGANIZATION_ID = O.ORGANIZATION_ID

LEFT JOIN {{ ref('dim_payers') }} PY
    ON E.PAYER_ID = PY.PAYER_ID

LEFT JOIN {{ ref('dim_date') }} D
    ON E.ENCOUNTER_START::DATE = D.CALENDAR_DATE