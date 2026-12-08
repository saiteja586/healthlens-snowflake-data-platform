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

## Implementation Roadmap

- [x] Project initialization
- [x] Public healthcare dataset acquisition
- [x] Initial data exploration
- [x] Primary key validation
- [x] Referential integrity validation
- [x] Automated Python data profiling
- [x] Source data profiling documentation
- [x] Automated unit testing
- [ ] Snowflake environment configuration
- [ ] Historical data ingestion
- [ ] AWS S3 integration
- [ ] Automated Snowpipe ingestion
- [ ] FHIR JSON processing
- [ ] Incremental data processing
- [ ] dbt dimensional modeling
- [ ] Data quality and governance
- [ ] Performance optimization
- [ ] Healthcare analytics dashboard
- [ ] CI/CD implementation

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

## Project Status

Under active development.

## Disclaimer

HealthLens is an independent educational and portfolio project. It uses publicly available and synthetic healthcare datasets. No proprietary employer data, confidential source code, or private patient records are used. The platform is not intended for clinical decision-making.