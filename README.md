# HealthLens — Cloud-Native Healthcare Data Engineering Platform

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

## Planned Technology Stack

| Category | Technology |
|---|---|
| Data Warehouse | Snowflake |
| Programming | Python, SQL |
| Cloud Storage | Amazon S3 |
| Data Ingestion | COPY INTO, Snowpipe |
| Incremental Processing | Snowflake Streams and Tasks |
| Data Transformation | dbt, Snowpark, Dynamic Tables |
| Healthcare Data | Synthea, CMS Open Data, FHIR |
| Data Modeling | Star Schema, SCD Type 2 |
| Testing | pytest, dbt Tests |
| Visualization | Streamlit |
| CI/CD | GitHub Actions |
| Version Control | Git, GitHub |

## Architecture

Public Healthcare Datasets → Python Ingestion → Amazon S3 → Snowflake Raw Layer → Transformation Layer → Analytical Data Marts → Streamlit Dashboard

The architecture will be implemented incrementally throughout the project.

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

- [x] Project initialization
- [x] Public healthcare dataset acquisition
- [x] Initial data exploration
- [x] Primary key validation
- [x] Referential integrity validation
- [x] Automated Python data profiling
- [x] Source data profiling documentation
- [x] Automated unit testing

### Phase 2 — Snowflake Foundation

- [x] Snowflake environment configuration
- [x] Snowflake warehouse and database creation
- [x] Six project-specific schemas
- [x] CSV file format configuration
- [x] Snowflake internal stage creation
- [x] Initial patient data ingestion
- [ ] Verify patient source-to-target reconciliation
- [ ] Verify primary key integrity
- [ ] Verify file-level duplicate-load prevention
- [ ] Verify ingestion history
- [x] Warehouse management
- [ ] Resource monitoring and cost controls

### Phase 3 — Automated Historical Ingestion

- [ ] Secure Python-to-Snowflake connectivity
- [ ] Metadata-driven ingestion framework
- [ ] Automated ingestion of all healthcare datasets
- [ ] Automated source-to-target reconciliation
- [ ] Persistent ingestion audit logging
- [ ] Dedicated healthcare claims ingestion
- [ ] Data lineage implementation

### Phase 4 — Cloud and Incremental Processing

- [ ] AWS S3 integration
- [ ] Snowflake external stages
- [ ] Automated Snowpipe ingestion
- [ ] FHIR JSON processing
- [ ] Incremental data processing
- [ ] Snowflake Streams and Tasks
- [ ] Snowflake Dynamic Tables

### Phase 5 — Transformation and Analytics

- [ ] dbt dimensional modeling
- [ ] Snowpark transformations
- [ ] Healthcare fact and dimension tables
- [ ] Healthcare claims analytics
- [ ] Data quality and governance
- [ ] Healthcare analytics dashboard
- [ ] Streamlit application

### Phase 6 — Production Readiness

- [ ] Role-based access control
- [ ] CI/CD implementation
- [ ] Automated integration testing
- [ ] Pipeline observability
- [ ] Failure recovery and retry mechanisms
- [ ] Performance optimization
- [ ] Final architecture documentation

## Data Sources

- Synthea: https://github.com/synthetichealth/synthea
- CMS Open Data: https://data.cms.gov/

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

## Automated Testing

The HealthLens source data profiler includes 16 automated
unit tests covering:

- Primary key uniqueness and completeness
- Foreign key referential integrity
- Conditional healthcare data exceptions
- Missing and orphan identifiers
- Empty dataset handling
- Recursive CSV file discovery
- Source identifier preservation
- JSON report generation

### Latest Test Results

| Metric | Result |
|---|---:|
| Total tests | 16 |
| Passed tests | 16 |
| Failed tests | 0 |
| Pass rate | 100% |
| Local test execution time | 0.55 seconds |

Run the tests locally:

    python -m pytest tests/ -v

### Documentation

- [Data Sources](data/README.md)
- [Source Data Profiling Report](docs/source_data_profile.md)
- [Data Dictionary](docs/data_dictionary.md)
- [System Architecture](docs/architecture.md)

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

The next implementation phase will introduce metadata-driven ingestion for all 16 source healthcare datasets.

## Project Status

Under active development.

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
