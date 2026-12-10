"""Unit tests for HealthLens raw table verification."""

from unittest.mock import MagicMock

import pytest

from scripts.verify_raw_tables import (
    get_expected_columns,
    validate_columns,
    verify_session,
    verify_tables,
)


@pytest.fixture
def expected_columns():

    return [
        ("ID", "VARCHAR"),
        ("NAME", "VARCHAR"),
        ("INGEST_SOURCE_FILE", "VARCHAR"),
        ("INGEST_FILE_ROW_NUMBER", "NUMBER(38,0)"),
        ("INGEST_TIMESTAMP", "TIMESTAMP_LTZ"),
        ("INGEST_RUN_ID", "VARCHAR(36)"),
    ]


@pytest.fixture
def actual_columns():

    return [
        ("ID", "TEXT", "YES", None, None, 16777216),
        ("NAME", "TEXT", "YES", None, None, 16777216),
        (
            "INGEST_SOURCE_FILE",
            "TEXT", "YES", None, None, 16777216,
        ),
        (
            "INGEST_FILE_ROW_NUMBER",
            "NUMBER", "YES", 38, 0, None,
        ),
        (
            "INGEST_TIMESTAMP",
            "TIMESTAMP_LTZ", "YES", None, None, None,
        ),
        (
            "INGEST_RUN_ID",
            "TEXT", "YES", None, None, 36,
        ),
    ]


def test_expected_columns():

    table = {
        "columns": ["ID", "NAME"],
    }

    columns = get_expected_columns(table)

    assert len(columns) == 6

    assert columns[0] == ("ID", "VARCHAR")

    assert columns[-1] == (
        "INGEST_RUN_ID",
        "VARCHAR(36)",
    )


def test_matching_columns(
    expected_columns,
    actual_columns,
):

    assert validate_columns(
        expected_columns,
        actual_columns,
    ) == []


def test_missing_column(
    expected_columns,
    actual_columns,
):

    errors = validate_columns(
        expected_columns,
        actual_columns[:-1],
    )

    assert errors

    assert "Column names or positions" in errors[0]


def test_incorrect_column_order(
    expected_columns,
    actual_columns,
):

    actual_columns[0], actual_columns[1] = (
        actual_columns[1],
        actual_columns[0],
    )

    assert validate_columns(
        expected_columns,
        actual_columns,
    )


def test_wrong_data_type(
    expected_columns,
    actual_columns,
):

    actual_columns[0] = (
        "ID", "NUMBER", "YES", 38, 0, None,
    )

    errors = validate_columns(
        expected_columns,
        actual_columns,
    )

    assert any(
        "expected type" in error
        for error in errors
    )


def test_invalid_nullability(
    expected_columns,
    actual_columns,
):

    actual_columns[0] = (
        "ID", "TEXT", "NO", None, None, 16777216,
    )

    errors = validate_columns(
        expected_columns,
        actual_columns,
    )

    assert any(
        "expected nullable" in error
        for error in errors
    )


def test_wrong_numeric_precision(
    expected_columns,
    actual_columns,
):

    actual_columns[3] = (
        "INGEST_FILE_ROW_NUMBER",
        "NUMBER", "YES", 10, 0, None,
    )

    errors = validate_columns(
        expected_columns,
        actual_columns,
    )

    assert any(
        "invalid precision" in error
        for error in errors
    )


def test_wrong_run_id_length(
    expected_columns,
    actual_columns,
):

    actual_columns[-1] = (
        "INGEST_RUN_ID",
        "TEXT", "YES", None, None, 100,
    )

    errors = validate_columns(
        expected_columns,
        actual_columns,
    )

    assert any(
        "expected length 36" in error
        for error in errors
    )


def test_valid_service_identity():

    cursor = MagicMock()

    cursor.fetchone.return_value = (
        "HEALTHLENS_INGEST_USER",
        "HEALTHLENS_INGEST_ROLE",
        "HEALTHLENS_WH",
        "HEALTHLENS_DB",
        "RAW",
    )

    verify_session(cursor)


def test_invalid_service_identity():

    cursor = MagicMock()

    cursor.fetchone.return_value = (
        "HEALTHLENS_INGEST_USER",
        "SYSADMIN",
        "HEALTHLENS_WH",
        "HEALTHLENS_DB",
        "RAW",
    )

    with pytest.raises(
        RuntimeError,
        match="Unexpected Snowflake role",
    ):

        verify_session(cursor)


def test_initial_state_verification(actual_columns):

    connection = MagicMock()

    cursor = MagicMock()

    connection.cursor.return_value = cursor

    cursor.__enter__.return_value = cursor

    cursor.fetchone.side_effect = [
        (
            "HEALTHLENS_INGEST_USER",
            "HEALTHLENS_INGEST_ROLE",
            "HEALTHLENS_WH",
            "HEALTHLENS_DB",
            "RAW",
        ),
        (1171,),
    ]

    cursor.fetchall.return_value = actual_columns

    config = {
        "snowflake": {
            "database": "HEALTHLENS_DB",
            "schema": "RAW",
        },
        "tables": [
            {
                "table_name": "PATIENTS",
                "load_order": 1,
                "columns": ["ID", "NAME"],
                "existing_baseline": True,
            }
        ],
    }

    result = verify_tables(
        connection,
        config,
        initial_state=True,
    )

    assert result["status"] == "PASS"

    assert result["passed_tables"] == 1

    assert result["total_records"] == 1171


def test_initial_state_count_mismatch(actual_columns):

    connection = MagicMock()

    cursor = MagicMock()

    connection.cursor.return_value = cursor

    cursor.__enter__.return_value = cursor

    cursor.fetchone.side_effect = [
        (
            "HEALTHLENS_INGEST_USER",
            "HEALTHLENS_INGEST_ROLE",
            "HEALTHLENS_WH",
            "HEALTHLENS_DB",
            "RAW",
        ),
        (100,),
    ]

    cursor.fetchall.return_value = actual_columns

    config = {
        "snowflake": {
            "database": "HEALTHLENS_DB",
            "schema": "RAW",
        },
        "tables": [
            {
                "table_name": "PATIENTS",
                "load_order": 1,
                "columns": ["ID", "NAME"],
                "existing_baseline": True,
            }
        ],
    }

    result = verify_tables(
        connection,
        config,
        initial_state=True,
    )

    assert result["status"] == "FAIL"

    assert result["failed_tables"] == 1