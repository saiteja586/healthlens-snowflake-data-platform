# HealthLens — Cloud-Native Healthcare Data Engineering Platform

[![HealthLens CI](https://github.com/saiteja586/healthlens-snowflake-data-platform/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/saiteja586/healthlens-snowflake-data-platform/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/saiteja586/healthlens-snowflake-data-platform)](https://github.com/saiteja586/healthlens-snowflake-data-platform/releases)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Snowflake](https://img.shields.io/badge/Snowflake-Data%20Cloud-29B5E8)
![AWS](https://img.shields.io/badge/AWS-S3-FF9900)
![dbt](https://img.shields.io/badge/dbt-Transformations-FF694B)
![Streamlit](https://img.shields.io/badge/Streamlit-Analytics-FF4B4B)

## Overview

HealthLens is an independent healthcare data engineering project designed to build a scalable, automated cloud data platform using Snowflake and publicly available synthetic healthcare datasets.

The platform focuses on modern ELT pipelines, incremental data processing, dimensional modeling, data quality, healthcare interoperability, and analytical reporting.

## Project Objectives

- Develop end-to-end healthcare data ingestion pipelines.
- Process structured CSV and semi-structured FHIR JSON data.
- Build a Snowflake-based analytical data warehouse.
- Implement incremental data processing and automated transformations.
- Develop dimensional data models using dbt.
- Implement automated data quality and governance controls.
- Optimize query performance and cloud resource utilization.
- Build interactive healthcare analytics dashboards.

## Technology Stack

| Category | Technology |
|---|---|
| Data Warehouse | Snowflake |
| Programming | Python, SQL |
| Cloud Storage | Amazon S3 |
| Data Ingestion | COPY INTO, Snowpipe, Internal and External Stages |
| Incremental Processing | Snowflake Streams and Tasks, MERGE |
| Data Transformation | dbt, Snowpark Python, Dynamic Tables |
| Healthcare Data | Synthea synthetic CSV data, synthetic FHIR JSON |
| Data Modeling | Star schema, fact and dimension tables |
| Testing | pytest, dbt data tests, SQL reconciliation |
| Visualization | Streamlit in Snowflake |
| CI and Release Management | GitHub Actions |
| Security | Snowflake RBAC, RSA key-pair authentication, AWS IAM roles |
| Version Control | Git, GitHub |

## End-to-End Architecture

```mermaid
flowchart TD
    subgraph Historical["Historical batch ingestion"]
        A["Synthea CSV — 16 datasets"] --> B["Python metadata-driven ingestion"]
        B --> C["Snowflake internal stage / COPY INTO"]
        C --> D["RAW historical tables"]
        B --> R["Audit logging and reconciliation"]
    end

    subgraph Cloud["Cloud and incremental ingestion"]
        E["Synthetic incremental patient CSV"] --> F["Amazon S3"]
        F --> G["External stage / Snowpipe"]
        G --> H["Raw incremental patients"]
        H --> I["Streams and Tasks / MERGE"]
        F --> J["FHIR JSON ingestion"]
        J --> K["VARIANT / LATERAL FLATTEN"]
    end

    subgraph Transform["Snowflake transformation and analytics"]
        D --> L["Staging and standardized models"]
        D --> U["Unified patient dynamic table"]
        I --> U
        U --> L
        L --> M["dbt"]
        M --> N["Dimensions and encounter fact"]
        N --> O["Healthcare analytics marts"]
        N --> P["Snowpark provider utilization"]
        O --> Q["Streamlit dashboard"]
        P --> Q
    end

    subgraph Delivery["CI and release automation"]
        S["GitHub feature branch / PR"] --> T["GitHub Actions CI"]
        T --> V["Merge and version tag"]
        V --> W["Validated GitHub release"]
    end
```

Historical batch ingestion and incremental cloud ingestion use distinct loading paths. The FHIR JSON demonstration illustrates semi-structured healthcare processing and is separate from the dimensional analytics pipeline. GitHub Actions automates repository validation and versioned release publication, not deployment to Snowflake.

## Project Achievements

| Metric | Result |
|---|---:|
| Historical source and target records reconciled | 471,836 |
| Historical source-to-target difference | 0 |
| Source CSV datasets | 16 |
| Source quality checks passed | 19 |
| Python unit tests passed locally | 118 |
| dbt models successfully built | 18 |
| dbt data tests executed successfully | 61 |
| Dashboard sections | 5 |
| Automated CI and release publication | Successful |

The incremental and healthcare analytics metrics are detailed in the corresponding sections below.

## Initial Dataset

The project uses the Synthea April 2020 synthetic healthcare dataset.

| Metric | Count |
|---|---:|
| Source CSV files | 16 |
| Total source records | 471,836 |
| Synthetic patients | 1,171 |
| Healthcare encounters | 53,346 |
| Medical observations | 299,697 |
| Healthcare providers | 5,855 |
| Healthcare organizations | 1,119 |
| Medical procedures | 34,981 |
| Medication records | 42,989 |
| Automated validation checks | 19 |
| Failed validation checks | 0 |
| Expected missing encounter IDs | 30,363 |
| Empty source datasets | 1 |

## Initial Data Quality Findings

- Validated five primary key candidates with no duplicate or missing identifiers.
- Evaluated 14 foreign key relationships with no orphan identifiers.
- Identified 30,363 observations without encounter identifiers.
- Classified missing encounter identifiers into QOLS, DALY, and QALY observations for conditional validation.
- Identified an empty supplies dataset for empty-file handling.

## Implementation Roadmap

### Phase 1 — Project Foundation

- [x] Public synthetic dataset acquisition and profiling
- [x] Primary and foreign key validation
- [x] Source documentation and automated Python tests

### Phase 2 — Snowflake Foundation

- [x] Warehouse, database and project-specific schemas
- [x] CSV file format and internal stage
- [x] Initial patient ingestion and reconciliation
- [x] Warehouse management and resource monitoring configuration

### Phase 3 — Automated Historical Ingestion

- [x] Key-pair authentication and dedicated ingestion role
- [x] Metadata-driven loading of 16 configured healthcare datasets
- [x] Source-to-target reconciliation, lineage and persistent audit logging
- [x] Duplicate-load prevention for sequential reruns

### Phase 4 — Cloud and Incremental Processing

- [x] Amazon S3, storage integration and external stages
- [x] Snowpipe patient ingestion
- [x] Streams, Tasks and MERGE-based incremental processing
- [x] Dynamic Tables and FHIR JSON processing

### Phase 5 — Transformation and Analytics

- [x] dbt staging models, dimensions, encounter fact and analytics marts
- [x] dbt data quality tests and SQL reconciliation scripts
- [x] Snowpark Python provider utilization
- [x] Streamlit healthcare analytics dashboard

### Phase 6 — Validation and Portfolio Delivery

- [x] Role-based access control
- [x] Python unit testing and GitHub Actions CI
- [x] Automated versioned GitHub releases
- [x] Final architecture and dashboard documentation

### Potential Future Enhancements (Outside Current Scope)

- Dedicated claims transaction or claim-line dataset ingestion
- Automated Snowflake deployment and multi-environment promotion
- Automated cloud integration tests and comprehensive operational monitoring
- Additional performance benchmarking and failure-recovery automation

## Data Sources

- [Synthea synthetic patient generator](https://github.com/synthetichealth/synthea)
- [Synthea sample datasets](https://synthetichealth.github.io/synthea-sample-data/)
- Synthetic incremental patient CSV batches and a synthetic FHIR JSON example

This project uses Synthea's encounter cost and payer coverage fields for simulated financial analytics; it does not ingest a separate claims transaction dataset or production healthcare data.

## Getting Started

### Prerequisites

- Python 3.11
- Git
- Visual Studio Code
- Windows PowerShell or an equivalent terminal

### Clone the Repository

```bash
git clone https://github.com/saiteja586/healthlens-snowflake-data-platform.git
cd healthlens-snowflake-data-platform
```

### Create a Python Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Download the Source Dataset

Download the Synthea April 2020 synthetic healthcare CSV dataset using the instructions provided in [data/README.md](data/README.md).

Extract the dataset into:

`data/raw/synthea/`

### Run the Source Data Profiler

```bash
python scripts/profile_source_data.py
```

The generated profiling report is available at:

`data/generated/source_profile.json`

## Automated Testing and Release Management

The Python test suite covers source profiling, source validation, Snowflake connection configuration, stage management, COPY loading, raw table generation and verification, and audit logging. Source-level checks cover key integrity, expected healthcare data exceptions, empty files and identifier preservation.

### Verified Test Results

| Metric | Result |
|---|---:|
| Local Python unit tests passed | 118 |
| Source data quality checks passed | 19 |
| Historical source-to-target record difference | 0 |
| dbt data tests executed successfully | 61 |
| GitHub Actions PR and main validation | Successful |

Run the Python tests locally:

```bash
python -m pytest tests/ -q
```

### GitHub Actions

- [CI workflow](.github/workflows/ci.yml): Python 3.11, dependency installation and compatibility checks, syntax validation and pytest on pull requests and pushes to main.
- [Release workflow](.github/workflows/release.yml): reusable CI validation, version tag and main-commit validation, and automated GitHub release publication with generated notes.
- [Published releases](https://github.com/saiteja586/healthlens-snowflake-data-platform/releases)

The CI workflow does not require Snowflake or AWS credentials. Cloud ingestion and analytics were exercised separately in the personal Snowflake environment. Automated deployment to Snowflake is outside the completed scope.

### Documentation

- [Data Sources](data/README.md)
- [Source Data Profiling Report](docs/source_data_profile.md)
- [Data Dictionary](docs/data_dictionary.md)
- [System Architecture](docs/architecture.md)
- [Snowflake Implementation](docs/snowflake_implementation.md)

## Project Team

- Sai Teja Ponthagani — Repository Owner
- Divya — Collaborator

## Snowflake Implementation

HealthLens uses Snowflake as its central cloud data warehouse.

### Infrastructure

- Dedicated X-Small virtual warehouse with automatic suspension and resumption.
- Independent healthcare database.
- Six project-specific schemas for ingestion, transformation, analytics, reporting, auditing and error handling.
- Reusable CSV file format.
- Named internal stage for historical data ingestion.

### Snowflake Resources

| Resource | Name |
|---|---|
| Virtual Warehouse | HEALTHLENS_WH |
| Database | HEALTHLENS_DB |
| Raw Schema | RAW |
| Transformation Schema | STAGING |
| Analytics Schema | ANALYTICS |
| Reporting Schema | MARTS |
| Audit Schema | AUDIT |
| Error Handling Schema | QUARANTINE |
| Internal Stage | SYNTHEA_STAGE |
| CSV File Format | SYNTHEA_CSV_FORMAT |

### Historical Ingestion

The initial patient ingestion pipeline uses Snowflake internal stages and the COPY INTO command.

The source data contains 1,171 synthetic patient records.

The pipeline includes:

- Source file verification.
- Strict CSV parsing.
- Raw table ingestion.
- Source-to-target record count reconciliation.
- Primary key integrity validation.
- File-level duplicate-load prevention.
- Ingestion history monitoring.

This initial patient pipeline was subsequently expanded into a metadata-driven ingestion framework for all 16 configured datasets.

## Project Status

**Portfolio implementation complete.**

HealthLens demonstrates an end-to-end healthcare data engineering platform with historical and incremental ingestion, transformations, dimensional modeling, reconciliation, native analytics and a dashboard, supported by automated CI and release publication. See the [Releases page](https://github.com/saiteja586/healthlens-snowflake-data-platform/releases) for the current version.

The Streamlit dashboard was validated in a Snowflake workspace; a publicly hosted app and automated cloud deployment are not included.

## Disclaimer

HealthLens is an independent educational and portfolio project. It uses publicly available and synthetic healthcare datasets. No proprietary employer data, confidential source code, or private patient records are used. The platform is not intended for clinical decision-making.

## Automated Historical Ingestion

HealthLens implements a metadata-driven historical ingestion pipeline for the Synthea April 2020 healthcare dataset.

### Implemented Capabilities

- Centralized configuration for 16 healthcare datasets.
- Secure Snowflake connectivity using RSA key-pair authentication.
- Role-based access control and warehouse resource monitoring.
- Automated source CSV validation and SHA-256 checksums.
- Automated file uploads using Snowflake PUT.
- Metadata-driven COPY INTO operations.
- Record-level ingestion lineage.
- Persistent pipeline and dataset audit logging.
- Source-to-target count reconciliation.
- Transaction commit and rollback support.
- Duplicate-load prevention for sequential historical ingestion reruns.
- Primary and foreign key integrity validation.

### Historical Ingestion Results

| Metric | Result |
|---|---:|
| Configured datasets | 16 |
| Non-empty datasets | 15 |
| Expected empty datasets | 1 |
| Total source records | 471,836 |
| Total Snowflake records | 471,836 |
| Source-to-target difference | 0 |
| Failed datasets | 0 |
| Additional records loaded during rerun | 0 |

### Execute Historical Ingestion

```bash
python -m scripts.ingest_synthea --commit
```

The pipeline validates source files, uploads required datasets, executes Snowflake COPY operations, reconciles record counts and persists ingestion audit information.

Previously loaded datasets are skipped when the configured ingestion safeguards are satisfied.

## AWS S3 and Incremental Data Ingestion

HealthLens supports automated cloud-based ingestion of structured CSV and semi-structured FHIR JSON healthcare data.

### Implemented Capabilities

- Amazon S3 cloud storage integration.
- Secure IAM role-based authentication.
- Snowflake storage integrations and external stages.
- Event-driven Snowpipe ingestion using S3 notifications and SQS.
- Append-only Streams for change tracking.
- Triggered Tasks for automated incremental processing.
- MERGE-based patient inserts and updates.
- Dynamic Tables for declarative transformations and analytics.
- FHIR JSON ingestion using the VARIANT data type.
- Nested healthcare resource extraction using LATERAL FLATTEN.

### Incremental Ingestion Results

| Metric | Result |
|---|---:|
| Historical patient records preserved | 1,171 |
| Incremental CSV batches | 2 |
| Raw incremental records | 5 |
| Unique incremental patients | 4 |
| Unified patient population | 1,175 |
| FHIR bundles ingested | 1 |
| FHIR patient resources extracted | 2 |

The incremental pipeline preserves raw incoming records while maintaining the latest processed patient state in the staging layer.

## dbt Transformation and Analytics Layer

HealthLens implements a modular ELT transformation layer
using dbt and Snowflake.

### Staging Layer

- 9 standardized healthcare staging views
- Historical and incremental patient integration
- Data type conversion and standardized attributes
- Source relationships and data quality validation

### Dimensional Modeling

- DIM_PATIENTS
- DIM_PROVIDERS
- DIM_ORGANIZATIONS
- DIM_PAYERS
- DIM_DATE
- FCT_ENCOUNTERS

### Analytics Marts

- MART_PATIENT_SUMMARY
- MART_PAYER_PERFORMANCE
- MART_MONTHLY_UTILIZATION

### Validation

- 18 successfully built dbt models
- 9 staging views and 9 analytics tables
- 61 successfully executed dbt data quality tests
- Deterministic surrogate keys
- Primary and foreign key integrity validation
- Source-to-target reconciliation

## Snowpark Python Analytics

Implemented native Snowpark Python transformations using
a reusable Snowflake stored procedure.

### Provider Utilization Analytics

- Snowpark DataFrame transformations.
- Provider-level healthcare encounter aggregation.
- Distinct patient volume analysis.
- Simulated claim cost and payer coverage analysis.
- Fact-to-dimension joins.
- Repeatable analytical table generation.
- Source-to-target reconciliation.
- Provider key uniqueness and completeness validation.

### Snowflake Objects

- Procedure: ANALYTICS.BUILD_PROVIDER_UTILIZATION
- Table: ANALYTICS.SNOWPARK_PROVIDER_UTILIZATION

The generated analytical table serves as a data source
for the Streamlit healthcare dashboard.



## Streamlit Healthcare Analytics Dashboard

HealthLens includes an interactive healthcare analytics dashboard
built using Streamlit in Snowflake, powered by dbt dimensional
models and Snowpark Python transformations.

### Executive Overview

![Executive Overview](docs/screenshots/executive_overview.png)

### Patient Demographics

![Patient Demographics](docs/screenshots/patient_demographics.png)

### Healthcare Utilization

![Healthcare Utilization](docs/screenshots/healthcare_utilization.png)

### Financial Analytics

![Financial Analytics](docs/screenshots/financial_analytics.png)

### Provider Analytics

![Provider Analytics](docs/screenshots/provider_analytics.png)

### Verified Healthcare Metrics

| Metric | Value |
|---|---:|
| Historical source records | 471,836 |
| Total patients | 1,175 |
| Healthcare encounters | 53,346 |
| Healthcare providers | 5,855 |
| Insurance payers | 10 |
| Simulated claim cost | $6,868,312.95 |
| Payer coverage | $3,307,391.57 |
| Uncovered cost | $3,560,921.38 |

All healthcare and financial metrics are derived from
publicly available synthetic Synthea data.
