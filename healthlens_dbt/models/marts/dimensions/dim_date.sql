-- Project: HealthLens
-- Model: dim_date
-- Grain: One record per calendar day

{{ config(materialized='table') }}

WITH date_bounds AS (

    SELECT
        MIN(ENCOUNTER_START::DATE) AS MIN_DATE,
        MAX(ENCOUNTER_START::DATE) AS MAX_DATE

    FROM {{ ref('stg_encounters') }}

),

calendar_dates AS (

    SELECT
        DATEADD(
            DAY,
            F.VALUE::INTEGER,
            B.MIN_DATE
        )::DATE AS CALENDAR_DATE

    FROM date_bounds B,

    LATERAL FLATTEN(
        INPUT => ARRAY_GENERATE_RANGE(
            0,
            DATEDIFF(DAY, B.MIN_DATE, B.MAX_DATE) + 1
        )
    ) F

)

SELECT
    TO_NUMBER(
        TO_CHAR(CALENDAR_DATE, 'YYYYMMDD')
    ) AS DATE_KEY,

    CALENDAR_DATE,
    YEAR(CALENDAR_DATE) AS YEAR_NUMBER,
    QUARTER(CALENDAR_DATE) AS QUARTER_NUMBER,
    MONTH(CALENDAR_DATE) AS MONTH_NUMBER,
    MONTHNAME(CALENDAR_DATE) AS MONTH_NAME,
    DAY(CALENDAR_DATE) AS DAY_NUMBER,
    DAYNAME(CALENDAR_DATE) AS DAY_NAME,
    DAYOFWEEKISO(CALENDAR_DATE) AS DAY_OF_WEEK,

    CASE
        WHEN DAYOFWEEKISO(CALENDAR_DATE) IN (6, 7)
        THEN TRUE
        ELSE FALSE
    END AS IS_WEEKEND

FROM calendar_dates