-- =====================================================
-- Project: HealthLens
-- Component: Snowpark Provider Utilization Analytics
-- Environment: Personal Development
-- =====================================================


-- 1. Configure session context

USE ROLE SYSADMIN;

USE WAREHOUSE HEALTHLENS_WH;

USE DATABASE HEALTHLENS_DB;

USE SCHEMA ANALYTICS;


-- 2. Create Snowpark Python stored procedure

CREATE OR REPLACE PROCEDURE
    HEALTHLENS_DB.ANALYTICS.BUILD_PROVIDER_UTILIZATION()

RETURNS VARCHAR

LANGUAGE PYTHON

RUNTIME_VERSION = '3.11'

PACKAGES = ('snowflake-snowpark-python')

HANDLER = 'main'

EXECUTE AS CALLER

AS
$$

from snowflake.snowpark import Session

from snowflake.snowpark.functions import (
    col,
    count,
    count_distinct,
    sum as sf_sum,
    avg,
    round as sf_round,
    lit
)


def main(session: Session) -> str:

    # Read the encounter fact table

    encounters = session.table(
        "HEALTHLENS_DB.ANALYTICS.FCT_ENCOUNTERS"
    )


    # Read the provider dimension

    providers = session.table(
        "HEALTHLENS_DB.ANALYTICS.DIM_PROVIDERS"
    ).select(
        "PROVIDER_KEY",
        "PROVIDER_ID",
        "PROVIDER_NAME",
        "SPECIALITY",
        "STATE"
    )


    # Aggregate healthcare encounters by provider

    metrics = encounters.group_by(
        "PROVIDER_KEY"
    ).agg(

        count(lit(1)).alias(
            "TOTAL_ENCOUNTERS"
        ),

        count_distinct(
            col("PATIENT_KEY")
        ).alias(
            "UNIQUE_PATIENTS"
        ),

        sf_sum(
            col("TOTAL_CLAIM_COST")
        ).alias(
            "TOTAL_CLAIM_COST"
        ),

        sf_sum(
            col("PAYER_COVERAGE")
        ).alias(
            "TOTAL_PAYER_COVERAGE"
        ),

        sf_sum(
            col("UNCOVERED_COST")
        ).alias(
            "TOTAL_UNCOVERED_COST"
        ),

        sf_round(
            avg(col("TOTAL_CLAIM_COST")),
            2
        ).alias(
            "AVG_ENCOUNTER_COST"
        )

    )


    # Enrich aggregated metrics with provider attributes

    result = metrics.join(
        providers,
        on="PROVIDER_KEY",
        how="inner"
    )


    # Persist the analytical output

    target_table = (
        "HEALTHLENS_DB.ANALYTICS."
        "SNOWPARK_PROVIDER_UTILIZATION"
    )

    result.write.mode(
        "overwrite"
    ).save_as_table(
        target_table
    )


    # Return execution results

    total_records = session.table(
        target_table
    ).count()

    return (
        f"SUCCESS: Provider utilization table created. "
        f"Records: {total_records}"
    )

$$;


-- 3. Execute the Snowpark procedure

CALL HEALTHLENS_DB.ANALYTICS.BUILD_PROVIDER_UTILIZATION();


-- 4. Verify generated table

SELECT COUNT(*) AS TOTAL_PROVIDERS

FROM HEALTHLENS_DB.ANALYTICS.SNOWPARK_PROVIDER_UTILIZATION;


-- 5. Explore top providers by encounter volume

SELECT
    PROVIDER_NAME,
    SPECIALITY,
    TOTAL_ENCOUNTERS,
    UNIQUE_PATIENTS,
    TOTAL_CLAIM_COST,
    TOTAL_PAYER_COVERAGE,
    AVG_ENCOUNTER_COST

FROM HEALTHLENS_DB.ANALYTICS.SNOWPARK_PROVIDER_UTILIZATION

ORDER BY TOTAL_ENCOUNTERS DESC

LIMIT 10;


-- 6. Verify source-to-target reconciliation

WITH SOURCE_DATA AS (

    SELECT
        COUNT(*) AS SOURCE_ENCOUNTERS,

        COUNT(DISTINCT PROVIDER_KEY)
            AS SOURCE_PROVIDERS,

        SUM(TOTAL_CLAIM_COST)
            AS SOURCE_COST

    FROM HEALTHLENS_DB.ANALYTICS.FCT_ENCOUNTERS

),

TARGET_DATA AS (

    SELECT
        SUM(TOTAL_ENCOUNTERS)
            AS TARGET_ENCOUNTERS,

        COUNT(*) AS TARGET_PROVIDERS,

        SUM(TOTAL_CLAIM_COST)
            AS TARGET_COST

    FROM HEALTHLENS_DB.ANALYTICS.SNOWPARK_PROVIDER_UTILIZATION

)

SELECT
    SOURCE_ENCOUNTERS,
    TARGET_ENCOUNTERS,

    TARGET_ENCOUNTERS - SOURCE_ENCOUNTERS
        AS ENCOUNTER_DIFFERENCE,

    SOURCE_PROVIDERS,
    TARGET_PROVIDERS,

    TARGET_PROVIDERS - SOURCE_PROVIDERS
        AS PROVIDER_DIFFERENCE,

    TARGET_COST - SOURCE_COST
        AS COST_DIFFERENCE,

    CASE
        WHEN SOURCE_ENCOUNTERS = TARGET_ENCOUNTERS
         AND SOURCE_PROVIDERS = TARGET_PROVIDERS
         AND SOURCE_COST = TARGET_COST
        THEN 'PASS'
        ELSE 'FAIL'
    END AS VALIDATION_STATUS

FROM SOURCE_DATA
CROSS JOIN TARGET_DATA;


-- 7. Verify provider key uniqueness

SELECT
    COUNT(*) AS TOTAL_RECORDS,

    COUNT(DISTINCT PROVIDER_KEY)
        AS UNIQUE_PROVIDER_KEYS,

    COUNT(*) - COUNT(PROVIDER_KEY)
        AS NULL_KEYS,

    CASE
        WHEN COUNT(*) > 0
         AND COUNT(*) = COUNT(DISTINCT PROVIDER_KEY)
         AND COUNT(*) = COUNT(PROVIDER_KEY)
        THEN 'PASS'
        ELSE 'FAIL'
    END AS VALIDATION_STATUS

FROM HEALTHLENS_DB.ANALYTICS.SNOWPARK_PROVIDER_UTILIZATION;