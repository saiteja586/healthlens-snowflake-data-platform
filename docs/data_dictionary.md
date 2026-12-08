# HealthLens — Healthcare Data Dictionary

## Overview

This document describes the initial Synthea April 2020 CSV datasets used by the HealthLens data platform.

## Source Tables

| Table | Records | Primary Key | Description |
|---|---:|---|---|
| PATIENTS | 1,171 | Id | Synthetic patient demographics |
| ENCOUNTERS | 53,346 | Id | Medical visits and financial information |
| PROVIDERS | 5,855 | Id | Healthcare professionals |
| ORGANIZATIONS | 1,119 | Id | Healthcare facilities |
| PAYERS | 10 | Id | Insurance organizations |
| CONDITIONS | 8,376 | Not provided | Diagnoses and medical conditions |
| PROCEDURES | 34,981 | Not provided | Medical procedures |
| MEDICATIONS | 42,989 | Not provided | Medication records |
| OBSERVATIONS | 299,697 | Not provided | Clinical and population health measurements |
| ALLERGIES | 597 | Not provided | Patient allergies |
| CAREPLANS | 3,483 | Id — pending validation | Patient treatment plans |
| DEVICES | 78 | Pending validation | Medical devices |
| IMAGING_STUDIES | 855 | Pending validation | Medical imaging records |
| IMMUNIZATIONS | 15,478 | Not provided | Vaccination records |
| PAYER_TRANSITIONS | 3,801 | Not provided | Insurance coverage history |
| SUPPLIES | 0 | Not provided | Medical supplies |

## Core Entity: PATIENTS

| Column | Proposed Curated Data Type | Description |
|---|---|---|
| ID | VARCHAR | Unique patient identifier |
| BIRTHDATE | DATE | Patient birth date |
| DEATHDATE | DATE | Patient death date, when available |
| FIRST | VARCHAR | First name |
| LAST | VARCHAR | Last name |
| GENDER | VARCHAR | Gender |
| RACE | VARCHAR | Recorded race |
| ETHNICITY | VARCHAR | Recorded ethnicity |
| CITY | VARCHAR | City |
| STATE | VARCHAR | State |
| ZIP | VARCHAR | Postal code |
| HEALTHCARE_EXPENSES | NUMBER(18,2) | Simulated healthcare expenses |
| HEALTHCARE_COVERAGE | NUMBER(18,2) | Simulated healthcare coverage |

Synthetic SSN, passport, driver's license, address and other identifying fields will be restricted or excluded from analytics-facing models.

## Core Entity: ENCOUNTERS

| Column | Proposed Curated Data Type | Description |
|---|---|---|
| ID | VARCHAR | Unique encounter identifier |
| START | TIMESTAMP_TZ | Encounter start time |
| STOP | TIMESTAMP_TZ | Encounter end time |
| PATIENT | VARCHAR | Patient identifier |
| ORGANIZATION | VARCHAR | Organization identifier |
| PROVIDER | VARCHAR | Provider identifier |
| PAYER | VARCHAR | Insurance payer identifier |
| ENCOUNTERCLASS | VARCHAR | Encounter category |
| CODE | VARCHAR | Medical encounter code |
| DESCRIPTION | VARCHAR | Encounter description |
| BASE_ENCOUNTER_COST | NUMBER(18,2) | Base encounter cost |
| TOTAL_CLAIM_COST | NUMBER(18,2) | Total simulated encounter claim cost |
| PAYER_COVERAGE | NUMBER(18,2) | Amount covered by insurance |
| REASONCODE | VARCHAR | Reason code |
| REASONDESCRIPTION | VARCHAR | Reason description |

## Core Entity: OBSERVATIONS

| Column | Proposed Curated Data Type | Description |
|---|---|---|
| DATE | TIMESTAMP_TZ | Observation timestamp |
| PATIENT | VARCHAR | Patient identifier |
| ENCOUNTER | VARCHAR | Optional encounter identifier |
| CODE | VARCHAR | Observation code |
| DESCRIPTION | VARCHAR | Observation description |
| VALUE | VARCHAR | Original observation value |
| UNITS | VARCHAR | Measurement units |
| TYPE | VARCHAR | Observation value type |

Observation values are retained as strings during raw ingestion. Numeric conversion will be performed conditionally during transformation.

## Validated Table Relationships

| Child Table | Foreign Key | Parent Table |
|---|---|---|
| ENCOUNTERS | PATIENT | PATIENTS |
| ENCOUNTERS | PROVIDER | PROVIDERS |
| ENCOUNTERS | ORGANIZATION | ORGANIZATIONS |
| ENCOUNTERS | PAYER | PAYERS |
| PROVIDERS | ORGANIZATION | ORGANIZATIONS |
| CONDITIONS | PATIENT | PATIENTS |
| CONDITIONS | ENCOUNTER | ENCOUNTERS |
| PROCEDURES | PATIENT | PATIENTS |
| PROCEDURES | ENCOUNTER | ENCOUNTERS |
| MEDICATIONS | PATIENT | PATIENTS |
| MEDICATIONS | ENCOUNTER | ENCOUNTERS |
| MEDICATIONS | PAYER | PAYERS |
| OBSERVATIONS | PATIENT | PATIENTS |
| OBSERVATIONS | ENCOUNTER | ENCOUNTERS |

## Data Quality Rules

- Validated primary keys must be unique and non-null.
- Populated foreign keys must reference an existing parent record.
- Missing observation encounter IDs are permitted for QOLS, DALY and QALY measurements.
- Medical codes and postal codes must preserve their original string representation.
- Invalid numeric and timestamp conversions must be identified during transformation.
- Empty datasets must be handled without introducing artificial records.
- Original source files must remain unchanged.

## Limitations

The current dataset does not include dedicated claims and claims transaction files. These will be introduced through a newer synthetic dataset in a future phase.

The column definitions above describe selected core entities. Complete physical Snowflake schemas will be documented alongside their SQL definitions.

## Reference

https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary