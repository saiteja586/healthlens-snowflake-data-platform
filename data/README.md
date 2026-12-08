# Healthcare Data Sources

## Primary Dataset

Synthea Sample Synthetic Patient Records — April 2020 CSV Dataset.

Synthea generates fictional patient records that simulate healthcare histories, medical encounters, clinical observations, and financial information.

## Download

https://synthetichealth.github.io/synthea-sample-data/downloads/synthea_sample_data_csv_apr2020.zip

## Local Storage

Download and extract the dataset into `data/raw/synthea/`.

The original source datasets are excluded from Git version control.

## Dataset Inventory

| File | Records |
|---|---:|
| allergies.csv | 597 |
| careplans.csv | 3,483 |
| conditions.csv | 8,376 |
| devices.csv | 78 |
| encounters.csv | 53,346 |
| imaging_studies.csv | 855 |
| immunizations.csv | 15,478 |
| medications.csv | 42,989 |
| observations.csv | 299,697 |
| organizations.csv | 1,119 |
| patients.csv | 1,171 |
| payers.csv | 10 |
| payer_transitions.csv | 3,801 |
| procedures.csv | 34,981 |
| providers.csv | 5,855 |
| supplies.csv | 0 |

## Data Handling Policy

- Preserve the original source datasets without modification.
- Exclude raw datasets from GitHub.
- Use publicly available or synthetic healthcare datasets only.
- Document dataset versions and source locations.
- Perform transformations in dedicated processing layers.
- Review redistribution terms before publishing datasets.

## Planned Additional Data Sources

- Synthea claims and claims transaction datasets.
- Synthea FHIR R4 JSON records.
- CMS public healthcare datasets.

## References

- https://github.com/synthetichealth/synthea
- https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary
- https://data.cms.gov/