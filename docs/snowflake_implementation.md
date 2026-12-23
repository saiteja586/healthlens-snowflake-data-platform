# HealthLens — Snowflake Implementation

## Overview

This document describes the initial Snowflake infrastructure and historical ingestion implementation for the HealthLens healthcare data engineering platform.

## Infrastructure Configuration

| Parameter | Value |
|---|---|
| Cloud Provider | AWS |
| Region | Canada Central |
| Warehouse | HEALTHLENS_WH |
| Warehouse Type | STANDARD |
| Warehouse Size | X-Small |
| Auto Suspend | 60 seconds |
| Auto Resume | Enabled |
| Database | HEALTHLENS_DB |
| Initial Administration Role | SYSADMIN |

## SQL Implementation Files

| File | Responsibility |
|---|---|
| 01_create_infrastructure.sql | Creates the warehouse, database and schemas |
| 02_verify_environment.sql | Verifies infrastructure and session context |
| 03_create_file_formats.sql | Configures reusable CSV parsing rules |
| 04_create_internal_stages.sql | Creates the named internal stage |
| 05_manage_warehouse.sql | Checks and manages warehouse suspension |
| 01_create_raw_patients_table.sql | Defines the raw patient table |
| 02_load_patients.sql | Executes historical patient ingestion |
| 03_validate_patients.sql | Performs SQL-based reconciliation and validation |
| 04_monitor_ingestion.sql | Inspects Snowflake ingestion history |

## Raw Layer Design

All source patient columns are initially stored as VARCHAR to preserve parsed source values and avoid unintended data type conversions.

Explicit date, numeric and other type conversions will be introduced in the staging layer.

## Ingestion Strategy

The initial historical ingestion pipeline uses a named internal stage and the COPY INTO command.

Strict error handling is enabled through ON_ERROR = ABORT_STATEMENT.

Previously loaded files are protected against routine duplicate loading using Snowflake file-loading metadata and FORCE = FALSE.

## Patient Ingestion Baseline

| Metric | Expected Value |
|---|---:|
| Source records | 1,171 |
| Target records | 1,171 |
| Record count difference | 0 |
| Unique patient identifiers | 1,171 |
| Missing patient identifiers | 0 |
| Duplicate patient identifiers | 0 |
| Ingestion errors | 0 |

Actual validation results must be confirmed against Snowflake execution outputs.

## Cost Management

The development warehouse is configured with automatic suspension and resumption. The warehouse is manually checked and suspended after development activities.

## Security

Only personal cloud accounts and synthetic healthcare datasets are used. Credentials and raw data files are excluded from Git version control.

## Current Limitations

- File upload is currently manual.
- Historical ingestion has initially been implemented for the patients dataset.
- Source count reconciliation uses a fixed expected count.
- Persistent audit logging has not yet been implemented.
- Dedicated least-privilege project roles remain planned.
- Resource monitoring configuration remains planned.

## Metadata-Driven Historical Ingestion

### Implementation Components

| Component | Responsibility |
|---|---|
| config/synthea_tables.json | Centralized dataset configuration |
| scripts/snowflake_connection.py | Secure Snowflake authentication |
| scripts/generate_raw_tables.py | Metadata-driven raw table DDL generation |
| scripts/verify_raw_tables.py | Raw schema verification |
| scripts/source_validator.py | Source CSV structural validation |
| scripts/stage_manager.py | Automated PUT and LIST operations |
| scripts/copy_loader.py | Lineage-aware historical COPY operations |
| scripts/audit_logger.py | Persistent ingestion audit tracking |
| scripts/ingest_synthea.py | Historical ingestion orchestration |

### Ingestion Workflow

1. Load centralized dataset configuration.
2. Validate source CSV files.
3. Identify datasets requiring ingestion.
4. Upload required source files to the Snowflake internal stage.
5. Execute lineage-aware COPY INTO operations.
6. Reconcile source and target record counts.
7. Persist audit and data quality results.
8. Commit successful ingestion transactions.

### Ingestion Lineage

New automated loads populate the following columns:

- INGEST_SOURCE_FILE
- INGEST_FILE_ROW_NUMBER
- INGEST_TIMESTAMP
- INGEST_RUN_ID

The original PATIENTS bootstrap records are preserved without retroactively generated lineage values.

### Audit Tables

- HEALTHLENS_DB.AUDIT.INGESTION_RUNS
- HEALTHLENS_DB.AUDIT.INGESTION_DETAILS
- HEALTHLENS_DB.AUDIT.DATA_QUALITY_RESULTS

### Integration Results

The historical ingestion pipeline successfully reconciled 471,836 records across 16 configured datasets.

A subsequent execution skipped all 15 populated datasets, identified SUPPLIES as an expected empty dataset and loaded zero additional records.

### Current Limitations

- Historical ingestion assumes a single active ingestion writer.
- The original patient baseline is verified by record count.
- Failed ingestion transactions roll back associated audit records.
- Incremental ingestion and cloud-based event-driven processing will be implemented in the next project phase.

## AWS S3 and Snowpipe Integration

### Cloud Architecture

Amazon S3 → S3 Event Notifications → Snowflake-managed SQS → Snowpipe → RAW Tables → Streams → Triggered Tasks → STAGING Tables → Dynamic Tables

### Cloud Implementation Scripts

| SQL Script | Responsibility |
|---|---|
| 01_create_storage_integration.sql | IAM role-based AWS integration |
| 02_create_external_stage.sql | External S3 stage configuration |
| 03_create_patient_snowpipe.sql | Automated CSV ingestion |
| 04_create_patient_stream_task.sql | Incremental patient transformation and MERGE |
| 05_create_dynamic_tables.sql | Unified patient data and healthcare cost summaries |
| 06_create_fhir_ingestion.sql | Automated FHIR JSON ingestion and extraction |

### Security

The AWS S3 bucket blocks public access. Snowflake accesses the incremental data prefix through a restricted IAM role and storage integration without embedding AWS access keys.

### Incremental Processing

Raw incremental tables preserve incoming records and ingestion lineage. Append-only Streams capture new records, while triggered Tasks transform incoming values and merge patient records into typed staging tables.

Dynamic Tables combine historical and incremental patient records and maintain aggregated healthcare expenditure summaries.

### Semi-Structured Data

FHIR collection bundles are stored in VARIANT columns. LATERAL FLATTEN and JSON path expressions extract individual Patient resources into relational views.

### Current Limitations

- Incremental testing uses small synthetic datasets.
- Patient updates use ingestion-time ordering rather than source-event-time ordering.
- FHIR extraction does not constitute complete FHIR standards validation.
- Snowpipe and Dynamic Table refreshes may incur compute charges.

## Phase 4: dbt Transformation and Analytics

### Implementation

- Developed 9 reusable staging models.
- Implemented 5 dimension tables and 1 encounter fact table.
- Built 3 healthcare analytics marts.
- Implemented deterministic surrogate keys using MD5.
- Configured dbt source definitions and model dependencies.
- Configured schema naming for Snowflake analytics models.
- Implemented uniqueness, non-null, accepted-value,
  and referential integrity tests.

### Execution Environment

- Snowflake native dbt Workspaces
- dbt Core 1.9.4
- Snowflake adapter 1.9.2

### Verified Execution Results

- Total dbt models: 18
- Successfully executed dbt tests: 61
- Execution errors: 0

### Known Limitation

Two additional monthly utilization tests are defined
in the local dbt configuration but were not discovered
by the Snowsight runtime.

## Phase 5: Snowpark Python Analytics

### Implementation

- Implemented a native Python stored procedure in Snowflake.
- Used Snowpark DataFrames to process healthcare encounter data.
- Aggregated provider utilization and financial measures.
- Enriched analytical metrics using the provider dimension.
- Persisted results in an analytics-ready Snowflake table.
- Implemented overwrite-based refresh behavior.
- Configured caller-rights execution.

### Technology

- Snowpark Python
- Python 3.11 runtime
- Snowflake stored procedures
- Snowflake virtual warehouse

### Validation

- Source-to-target encounter reconciliation.
- Provider count reconciliation.
- Financial measure reconciliation.
- Provider key uniqueness and completeness checks.


## Phase 6: Streamlit Healthcare Analytics Dashboard

### Implementation

- Developed an interactive five-page healthcare analytics dashboard.
- Integrated Snowflake dbt dimensional models and analytics marts.
- Integrated Snowpark-generated provider utilization metrics.
- Implemented reusable Snowflake queries and result caching.
- Implemented interactive dashboard navigation and data refresh.
- Configured a dedicated Streamlit execution role.
- Granted read-only permissions to eight analytics tables.

### Runtime Configuration

- Platform: Streamlit in Snowflake
- Runtime: Container Runtime
- Compute Pool: SYSTEM_COMPUTE_POOL_CPU
- Query Warehouse: HEALTHLENS_WH
- Execution Role: HEALTHLENS_STREAMLIT_ROLE
- Database: HEALTHLENS_DB
- Schema: ANALYTICS

### Verified Results

- Total patients: 1,175
- Healthcare encounters: 53,346
- Healthcare providers: 5,855
- Insurance payers: 10
- Simulated claim cost: $6,868,312.95
- Payer coverage: $3,307,391.57
- Uncovered cost: $3,560,921.38
- Application privileges verified: 12

### Dashboard Pages

1. Executive Overview
2. Patient Demographics
3. Healthcare Utilization
4. Financial Analytics
5. Provider Analytics

Dashboard screenshots are available under docs/screenshots/.

### Limitations

Dashboard refresh clears the application cache but does not
automatically execute dbt transformations or Snowpark procedures.

All analytical results are derived from synthetic healthcare data.
