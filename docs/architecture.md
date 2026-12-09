# HealthLens — System Architecture

## Architecture Overview

HealthLens is designed as an independent Snowflake-centric healthcare data engineering platform using publicly available and synthetic datasets.

## Architectural Layers

### 1. Source Layer

- Synthea synthetic healthcare CSV datasets.
- Synthea FHIR JSON records.
- CMS public healthcare APIs.
- Future synthetic claims datasets.

### 2. Ingestion Layer

- Python-based data extraction and validation.
- Snowflake internal stages for initial historical loading.
- Amazon S3 and Snowflake external stages for cloud ingestion.
- COPY INTO for historical batch loading.
- Snowpipe for automated file ingestion.

### 3. Raw Layer

- Preserve source values.
- Maintain ingestion metadata and source file lineage.
- Support structured and semi-structured healthcare records.
- Avoid modifying original source data.

### 4. Staging Layer

- Standardize data types.
- Validate relationships and business rules.
- Handle missing values and invalid records.
- Apply incremental processing and deduplication.

### 5. Analytics Layer

- Build dimensional fact and dimension tables.
- Implement reusable dbt transformations.
- Support healthcare utilization and financial analytics.
- Implement analytical business metrics.

### 6. Presentation Layer

- Streamlit healthcare analytics dashboards.
- Patient population analytics.
- Hospital utilization analytics.
- Healthcare financial analytics.
- Data quality monitoring.

## Proposed Snowflake Database Structure

| Schema | Responsibility |
|---|---|
| RAW | Original source records and ingestion metadata |
| STAGING | Standardized and validated records |
| ANALYTICS | Fact tables and dimensions |
| MARTS | Business-specific analytical models |
| AUDIT | Pipeline execution and validation results |
| QUARANTINE | Rejected records and error information |

## Compute Strategy

The initial implementation uses a single X-Small virtual warehouse with automatic suspension and resumption to minimize compute consumption.

Separate ingestion and transformation warehouses may be introduced during workload isolation and performance optimization exercises.

## Security Strategy

- Use personal cloud accounts and independent infrastructure.
- Implement role-based access control.
- Keep credentials outside source control.
- Restrict sensitive-looking synthetic patient attributes.
- Never use employer-owned data or proprietary code.

## Testing Strategy

- Python unit tests using pytest.
- Source-to-target record count validation.
- Snowflake SQL data quality tests.
- dbt uniqueness and relationship tests.
- Incremental processing and replay tests.

## Current Implementation

### Completed Components

- Public Synthea healthcare dataset acquisition.
- Automated Python data profiling across 471,836 records.
- Nineteen primary and foreign key validation checks.
- Sixteen automated Python unit tests.
- Snowflake virtual warehouse configuration.
- Snowflake database and schema creation.
- Reusable CSV file format.
- Named internal stage.
- Initial patient data ingestion pipeline.
- SQL-based patient validation and ingestion monitoring scripts.

### Current Data Flow

Local Synthea CSV File → Snowflake Internal Stage → COPY INTO → RAW.PATIENTS → SQL Validation

### Upcoming Components

- Metadata-driven historical ingestion.
- Secure Python-to-Snowflake connectivity.
- Automated source-to-target reconciliation.
- Persistent ingestion audit tables.
- AWS S3 external stage integration.
- Snowpipe and incremental processing.
- Dimensional modeling and healthcare analytics.

## Architecture Status

The architecture will evolve incrementally as each component is implemented and validated.