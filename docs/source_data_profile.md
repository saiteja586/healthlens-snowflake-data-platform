# HealthLens — Source Data Profiling Report

## Dataset Information

| Attribute | Value |
|---|---|
| Source | Synthea |
| Dataset version | April 2020 CSV |
| Data classification | Synthetic healthcare data |
| Profiling date | December 8, 2026 |
| Processing technology | Python and Pandas |
| Source files | 16 |
| Total records | 471,836 |
| Empty datasets | 1 |

## Automated Validation Results

| Metric | Result |
|---|---:|
| Primary key checks | 5 |
| Foreign key checks | 14 |
| Total validation checks | 19 |
| Passed validation checks | 19 |
| Failed validation checks | 0 |
| Duplicate primary keys | 0 |
| Missing primary keys | 0 |
| Orphan foreign keys | 0 |
| Overall validation status | PASS |

## Primary Key Validation

| Table | Records | Duplicate IDs | Missing IDs |
|---|---:|---:|---:|
| Patients | 1,171 | 0 | 0 |
| Encounters | 53,346 | 0 | 0 |
| Providers | 5,855 | 0 | 0 |
| Organizations | 1,119 | 0 | 0 |
| Payers | 10 | 0 | 0 |

## Observation Encounter Exceptions

The observations dataset contains 299,697 records, including 30,363 records without an encounter identifier.

| Observation Type | Missing Encounter IDs |
|---|---:|
| QOLS | 10,121 |
| DALY | 10,121 |
| QALY | 10,121 |
| Total | 30,363 |

These observation categories represent patient-level health measurements and are permitted to have missing encounter identifiers under the current validation rules.

All populated encounter identifiers reference existing encounter records.

The original source records are preserved without modification.

## Empty Dataset Handling

The supplies.csv file contains a valid CSV header but no data records. The profiler identifies this as an empty dataset without generating a processing failure.

## Observed Performance

The profiling stage processed 471,836 source records across 16 CSV files in approximately 1.68 seconds during one local execution, measured from the first profiling log entry to report generation.

This observation excludes interpreter startup and library import time and is not a formal performance benchmark.

## Report Generation

The automated profiling utility generates a structured JSON report containing:

- Source file inventory.
- Record counts and file sizes.
- Column-level missing value counts.
- Primary key validation results.
- Foreign key validation results.
- Expected and unexpected missing identifiers.
- Overall validation status.

Generated reports and original datasets are excluded from Git version control.

## Current Limitations

- Validation covers five primary keys and fourteen selected foreign key relationships.
- The implementation currently loads source datasets into memory.
- Dedicated claims and claims transaction files are not included in this dataset version.
- Snowflake ingestion and source-to-target validation have not yet been implemented.

## Next Steps

- Implement automated unit tests.
- Configure the Snowflake environment.
- Load historical healthcare datasets.
- Reconcile Snowflake target counts against the source profiling baseline.
- Extend validation using Snowflake SQL and dbt tests.