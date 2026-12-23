
"""
HealthLens Healthcare Analytics Platform

Streamlit dashboard powered by Snowflake,
dbt analytics marts, and Snowpark Python.
"""

import pandas as pd
import streamlit as st


# Application configuration

st.set_page_config(
    page_title="HealthLens Healthcare Analytics",
    page_icon="🏥",
    layout="wide"
)

connection = st.connection("snowflake")
session = connection.session()

DATABASE = "HEALTHLENS_DB"
SCHEMA = "ANALYTICS"
BASE = f"{DATABASE}.{SCHEMA}"


# Reusable query function

@st.cache_data(ttl=300)
def query_data(sql):
    return session.sql(sql).to_pandas()


def format_number(value):
    if pd.isna(value):
        return "N/A"
    return f"{int(value):,}"


def format_currency(value):
    if pd.isna(value):
        return "N/A"
    return f"${float(value):,.2f}"


# Header

st.title("🏥 HealthLens")
st.subheader("Healthcare Analytics Platform")

st.caption(
    "Synthetic healthcare analytics powered by "
    "Snowflake, dbt, Snowpark Python and AWS."
)


# Sidebar navigation

st.sidebar.title("HealthLens")

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Patient Demographics",
        "Healthcare Utilization",
        "Financial Analytics",
        "Provider Analytics"
    ]
)

if st.sidebar.button("Refresh Data"):
    st.cache_data.clear()

st.sidebar.divider()

st.sidebar.caption(
    "Source: Synthea synthetic healthcare data."
)

st.sidebar.caption(
    "Analytics reflect the latest materialized "
    "dbt and Snowpark outputs."
)


# =====================================================
# 1. Executive Overview
# =====================================================

if page == "Executive Overview":

    st.header("Executive Overview")

    kpis = query_data(f"""
        SELECT
            (
                SELECT COUNT(*)
                FROM {BASE}.DIM_PATIENTS
            ) AS TOTAL_PATIENTS,

            (
                SELECT COUNT(*)
                FROM {BASE}.FCT_ENCOUNTERS
            ) AS TOTAL_ENCOUNTERS,

            (
                SELECT COUNT(*)
                FROM {BASE}.DIM_PROVIDERS
            ) AS TOTAL_PROVIDERS,

            (
                SELECT COUNT(*)
                FROM {BASE}.DIM_PAYERS
            ) AS TOTAL_PAYERS
    """).iloc[0]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Patients",
        format_number(kpis["TOTAL_PATIENTS"])
    )

    c2.metric(
        "Healthcare Encounters",
        format_number(kpis["TOTAL_ENCOUNTERS"])
    )

    c3.metric(
        "Healthcare Providers",
        format_number(kpis["TOTAL_PROVIDERS"])
    )

    c4.metric(
        "Insurance Payers",
        format_number(kpis["TOTAL_PAYERS"])
    )

    st.divider()

    financials = query_data(f"""
        SELECT
            SUM(TOTAL_CLAIM_COST) AS TOTAL_COST,
            SUM(PAYER_COVERAGE) AS COVERED_COST,
            SUM(UNCOVERED_COST) AS UNCOVERED_COST
        FROM {BASE}.FCT_ENCOUNTERS
    """).iloc[0]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total Simulated Claim Cost",
        format_currency(financials["TOTAL_COST"])
    )

    c2.metric(
        "Total Payer Coverage",
        format_currency(financials["COVERED_COST"])
    )

    c3.metric(
        "Total Uncovered Cost",
        format_currency(financials["UNCOVERED_COST"])
    )

    st.subheader("Monthly Healthcare Encounters")

    monthly = query_data(f"""
        SELECT
            ENCOUNTER_MONTH,
            TOTAL_ENCOUNTERS
        FROM {BASE}.MART_MONTHLY_UTILIZATION
        ORDER BY ENCOUNTER_MONTH
    """)

    monthly["ENCOUNTER_MONTH"] = pd.to_datetime(
        monthly["ENCOUNTER_MONTH"]
    )

    st.line_chart(
        monthly.set_index("ENCOUNTER_MONTH")
    )


# =====================================================
# 2. Patient Demographics
# =====================================================

elif page == "Patient Demographics":

    st.header("Patient Demographics")

    left, right = st.columns(2)

    with left:

        st.subheader("Gender Distribution")

        gender = query_data(f"""
            SELECT
                GENDER,
                COUNT(*) AS PATIENT_COUNT
            FROM {BASE}.DIM_PATIENTS
            GROUP BY GENDER
            ORDER BY PATIENT_COUNT DESC
        """)

        st.bar_chart(
            gender.set_index("GENDER")
        )

    with right:

        st.subheader("Ethnicity Distribution")

        ethnicity = query_data(f"""
            SELECT
                COALESCE(ETHNICITY, 'UNKNOWN')
                    AS ETHNICITY,
                COUNT(*) AS PATIENT_COUNT
            FROM {BASE}.DIM_PATIENTS
            GROUP BY 1
            ORDER BY PATIENT_COUNT DESC
        """)

        st.bar_chart(
            ethnicity.set_index("ETHNICITY")
        )

    st.subheader("Historical and Incremental Patients")

    sources = query_data(f"""
        SELECT
            RECORD_SOURCE,
            COUNT(*) AS PATIENT_COUNT
        FROM {BASE}.DIM_PATIENTS
        GROUP BY RECORD_SOURCE
    """)

    st.bar_chart(
        sources.set_index("RECORD_SOURCE")
    )

    st.subheader("Patient Distribution by State")

    states = query_data(f"""
        SELECT
            STATE,
            COUNT(*) AS PATIENT_COUNT
        FROM {BASE}.DIM_PATIENTS
        GROUP BY STATE
        ORDER BY PATIENT_COUNT DESC
        LIMIT 15
    """)

    st.dataframe(
        states,
        use_container_width=True,
        hide_index=True
    )


# =====================================================
# 3. Healthcare Utilization
# =====================================================

elif page == "Healthcare Utilization":

    st.header("Healthcare Utilization")

    st.subheader("Encounters by Category")

    encounters = query_data(f"""
        SELECT
            ENCOUNTER_CLASS,
            COUNT(*) AS TOTAL_ENCOUNTERS
        FROM {BASE}.FCT_ENCOUNTERS
        GROUP BY ENCOUNTER_CLASS
        ORDER BY TOTAL_ENCOUNTERS DESC
    """)

    st.bar_chart(
        encounters.set_index("ENCOUNTER_CLASS")
    )

    st.subheader("Emergency and Inpatient Trends")

    trends = query_data(f"""
        SELECT
            ENCOUNTER_MONTH,
            EMERGENCY_ENCOUNTERS,
            INPATIENT_ENCOUNTERS
        FROM {BASE}.MART_MONTHLY_UTILIZATION
        ORDER BY ENCOUNTER_MONTH
    """)

    trends["ENCOUNTER_MONTH"] = pd.to_datetime(
        trends["ENCOUNTER_MONTH"]
    )

    st.line_chart(
        trends.set_index("ENCOUNTER_MONTH")
    )

    st.subheader("Patient Encounter Summary")

    utilization = query_data(f"""
        SELECT
            COUNT(*) AS TOTAL_PATIENTS,
            SUM(TOTAL_ENCOUNTERS) AS TOTAL_ENCOUNTERS,
            ROUND(AVG(TOTAL_ENCOUNTERS), 2)
                AS AVG_ENCOUNTERS_PER_PATIENT
        FROM {BASE}.MART_PATIENT_SUMMARY
    """)

    st.dataframe(
        utilization,
        use_container_width=True,
        hide_index=True
    )


# =====================================================
# 4. Financial Analytics
# =====================================================

elif page == "Financial Analytics":

    st.header("Financial Analytics")

    st.caption(
        "Financial measures represent simulated encounter "
        "costs and coverage, not actual adjudicated claims."
    )

    payer = query_data(f"""
        SELECT
            PAYER_NAME,
            TOTAL_ENCOUNTERS,
            UNIQUE_PATIENTS,
            TOTAL_CLAIM_COST,
            TOTAL_PAYER_COVERAGE,
            TOTAL_UNCOVERED_COST,
            COVERAGE_PERCENTAGE
        FROM {BASE}.MART_PAYER_PERFORMANCE
        ORDER BY TOTAL_CLAIM_COST DESC
    """)

    st.subheader("Simulated Claim Costs by Payer")

    cost_chart = payer[
        ["PAYER_NAME", "TOTAL_CLAIM_COST"]
    ].copy()

    cost_chart["TOTAL_CLAIM_COST"] = pd.to_numeric(
        cost_chart["TOTAL_CLAIM_COST"]
    )

    st.bar_chart(
        cost_chart.set_index("PAYER_NAME")
    )

    st.subheader("Covered and Uncovered Costs")

    coverage = payer[
        [
            "PAYER_NAME",
            "TOTAL_PAYER_COVERAGE",
            "TOTAL_UNCOVERED_COST"
        ]
    ].copy()

    for column in [
        "TOTAL_PAYER_COVERAGE",
        "TOTAL_UNCOVERED_COST"
    ]:
        coverage[column] = pd.to_numeric(
            coverage[column]
        )

    st.bar_chart(
        coverage.set_index("PAYER_NAME")
    )

    st.subheader("Insurance Payer Performance")

    st.dataframe(
        payer,
        use_container_width=True,
        hide_index=True
    )


# =====================================================
# 5. Snowpark Provider Analytics
# =====================================================

elif page == "Provider Analytics":

    st.header("Provider Utilization Analytics")

    st.caption(
        "Generated using the native Snowpark "
        "Python analytics stored procedure."
    )

    top_providers = query_data(f"""
        SELECT
            PROVIDER_NAME,
            SPECIALITY,
            TOTAL_ENCOUNTERS,
            UNIQUE_PATIENTS,
            TOTAL_CLAIM_COST,
            AVG_ENCOUNTER_COST
        FROM {BASE}.SNOWPARK_PROVIDER_UTILIZATION
        ORDER BY TOTAL_ENCOUNTERS DESC
        LIMIT 20
    """)

    st.subheader("Top Providers by Encounter Volume")

    st.bar_chart(
        top_providers[
            ["PROVIDER_NAME", "TOTAL_ENCOUNTERS"]
        ].set_index("PROVIDER_NAME")
    )

    st.subheader("Provider Performance Details")

    st.dataframe(
        top_providers,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Utilization by Provider Specialty")

    specialty = query_data(f"""
        SELECT
            COALESCE(SPECIALITY, 'UNKNOWN')
                AS SPECIALITY,
            SUM(TOTAL_ENCOUNTERS)
                AS TOTAL_ENCOUNTERS
        FROM {BASE}.SNOWPARK_PROVIDER_UTILIZATION
        GROUP BY 1
        ORDER BY TOTAL_ENCOUNTERS DESC
        LIMIT 15
    """)

    st.bar_chart(
        specialty.set_index("SPECIALITY")
    )


# Footer

st.divider()

st.caption(
    "HealthLens | Independent Data Engineering Portfolio "
    "| Synthetic Healthcare Data"
)
