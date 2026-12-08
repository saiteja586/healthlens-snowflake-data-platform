"""Unit tests for the HealthLens source data profiler."""

import json

import pandas as pd
import pytest

from scripts.profile_source_data import (
    discover_csv_files,
    load_csv,
    missing_mask,
    profile_dataframe,
    save_report,
    validate_primary_key,
    validate_foreign_key,
)


def make_dataframe(data):
    """Create a test dataframe with string columns."""

    return pd.DataFrame(data, dtype="string")


def test_valid_primary_keys():
    dataframe = make_dataframe({
        "Id": ["P001", "P002", "P003"]
    })

    result = validate_primary_key(dataframe)

    assert result["status"] == "PASS"
    assert result["unique_keys"] == 3
    assert result["duplicate_keys"] == 0
    assert result["missing_keys"] == 0


def test_duplicate_primary_keys():
    dataframe = make_dataframe({
        "Id": ["P001", "P001", "P002"]
    })

    result = validate_primary_key(dataframe)

    assert result["status"] == "FAIL"
    assert result["duplicate_keys"] == 1


def test_missing_primary_keys():
    dataframe = make_dataframe({
        "Id": ["P001", "", None, "   "]
    })

    result = validate_primary_key(dataframe)

    assert result["status"] == "FAIL"
    assert result["missing_keys"] == 3


def test_valid_foreign_keys():
    parent = make_dataframe({
        "Id": ["P001", "P002"]
    })

    child = make_dataframe({
        "PATIENT": ["P001", "P002", "P001"]
    })

    result = validate_foreign_key(
        child, parent, "PATIENT"
    )

    assert result["status"] == "PASS"
    assert result["orphan_keys"] == 0


def test_orphan_foreign_keys():
    parent = make_dataframe({
        "Id": ["P001", "P002"]
    })

    child = make_dataframe({
        "PATIENT": ["P001", "P999"]
    })

    result = validate_foreign_key(
        child, parent, "PATIENT"
    )

    assert result["status"] == "FAIL"
    assert result["orphan_keys"] == 1


def test_missing_foreign_keys():
    parent = make_dataframe({
        "Id": ["P001"]
    })

    child = make_dataframe({
        "PATIENT": ["P001", ""]
    })

    result = validate_foreign_key(
        child, parent, "PATIENT"
    )

    assert result["status"] == "FAIL"
    assert result["unexpected_missing_keys"] == 1


def test_expected_observation_exceptions():
    parent = make_dataframe({
        "Id": ["E001"]
    })

    child = make_dataframe({
        "ENCOUNTER": ["", "", "", "E001"],
        "DESCRIPTION": [
            "QOLS",
            "DALY",
            "QALY",
            "Blood Pressure",
        ],
    })

    result = validate_foreign_key(
        child,
        parent,
        "ENCOUNTER",
        allow_observation_exceptions=True,
    )

    assert result["status"] == "PASS"
    assert result["expected_missing_keys"] == 3
    assert result["unexpected_missing_keys"] == 0


def test_unexpected_observation_missing_encounter():
    parent = make_dataframe({
        "Id": ["E001"]
    })

    child = make_dataframe({
        "ENCOUNTER": [""],
        "DESCRIPTION": ["Blood Pressure"],
    })

    result = validate_foreign_key(
        child,
        parent,
        "ENCOUNTER",
        allow_observation_exceptions=True,
    )

    assert result["status"] == "FAIL"
    assert result["unexpected_missing_keys"] == 1


def test_observation_with_orphan_encounter():
    parent = make_dataframe({
        "Id": ["E001"]
    })

    child = make_dataframe({
        "ENCOUNTER": ["E999"],
        "DESCRIPTION": ["QOLS"],
    })

    result = validate_foreign_key(
        child,
        parent,
        "ENCOUNTER",
        allow_observation_exceptions=True,
    )

    assert result["status"] == "FAIL"
    assert result["orphan_keys"] == 1


def test_empty_csv_profile(tmp_path):
    csv_file = tmp_path / "supplies.csv"

    csv_file.write_text(
        "DATE,PATIENT,QUANTITY\n",
        encoding="utf-8",
    )

    dataframe = load_csv(csv_file)

    result = profile_dataframe(
        csv_file, dataframe
    )

    assert result["record_count"] == 0
    assert result["column_count"] == 3
    assert result["empty_file"] is True


def test_missing_source_directory(tmp_path):
    missing_directory = tmp_path / "not_found"

    with pytest.raises(FileNotFoundError):
        discover_csv_files(missing_directory)


def test_directory_without_csv_files(tmp_path):
    with pytest.raises(FileNotFoundError):
        discover_csv_files(tmp_path)


def test_recursive_csv_discovery(tmp_path):
    nested_directory = tmp_path / "nested"
    nested_directory.mkdir()

    csv_file = nested_directory / "patients.csv"

    csv_file.write_text(
        "Id\nP001\n",
        encoding="utf-8",
    )

    files = discover_csv_files(tmp_path)

    assert len(files) == 1
    assert files[0].name == "patients.csv"


def test_json_report_generation(tmp_path):
    output_path = (
        tmp_path / "reports" / "profile.json"
    )

    report = {
        "project": "HealthLens",
        "summary": {
            "status": "PASS"
        },
    }

    save_report(report, output_path)

    assert output_path.exists()

    with output_path.open(
        "r", encoding="utf-8"
    ) as file:
        loaded_report = json.load(file)

    assert loaded_report == report


def test_source_identifier_preservation(tmp_path):
    csv_file = tmp_path / "patients.csv"

    csv_file.write_text(
        "Id,ZIP\n00123,06051\n",
        encoding="utf-8",
    )

    dataframe = load_csv(csv_file)

    assert dataframe.loc[0, "Id"] == "00123"
    assert dataframe.loc[0, "ZIP"] == "06051"


def test_missing_value_detection():
    dataframe = make_dataframe({
        "VALUE": ["A", "", None, "   ", "B"]
    })

    result = missing_mask(dataframe["VALUE"])

    assert int(result.sum()) == 3