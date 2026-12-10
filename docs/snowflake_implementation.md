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