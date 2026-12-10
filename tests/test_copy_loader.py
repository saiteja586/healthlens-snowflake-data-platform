"""Unit tests for HealthLens historical COPY loader."""

from unittest.mock import MagicMock

import pytest

from scripts.copy_loader import (
    CopyLoader,
    build_copy_sql,
)

from scripts.stage_manager import build_stage_directory


RUN_ID = "12345678-1234-1234-1234-123456789012"

CHECKSUM = "a" * 64


@pytest.fixture
def config():

    return {
        "snowflake": {
            "database": "HEALTHLENS_DB",
            "schema": "RAW",
            "stage": "SYNTHEA_STAGE",
            "file_format": "SYNTHEA_CSV_FORMAT",
        }
    }


@pytest.fixture
def table():

    return {
        "table_name": "ORGANIZATIONS",
        "file_name": "organizations.csv",
        "columns": ["ID", "NAME"],
        "existing_baseline": False,
    }


@pytest.fixture
def source_metadata():

    return {
        "table_name": "ORGANIZATIONS",
        "file_name": "organizations.csv",
        "status": "PASS",
        "empty_file": False,
        "record_count": 10,
        "file_sha256": CHECKSUM,
    }


@pytest.fixture
def stage_metadata():

    directory = build_stage_directory(
        "ORGANIZATIONS",
        CHECKSUM,
    )

    return {
        "table_name": "ORGANIZATIONS",
        "source_sha256": CHECKSUM,
        "source_record_count": 10,
        "verification_status": "PASS",
        "stage_file": (
            directory + "organizations.csv.gz"
        ),
    }


@pytest.fixture
def mock_loader(config):

    connection = MagicMock()

    cursor = MagicMock()

    connection.cursor.return_value = cursor

    cursor.__enter__.return_value = cursor

    cursor.sfqid = "test-copy-query-id"

    cursor.description = [
        ("file",),
        ("status",),
        ("rows_parsed",),
        ("rows_loaded",),
        ("errors_seen",),
    ]

    return CopyLoader(connection, config), cursor


def test_copy_target(config, table):

    sql = build_copy_sql(
        config, table, CHECKSUM, RUN_ID
    )

    assert (
        'COPY INTO "HEALTHLENS_DB"."RAW"."ORGANIZATIONS"'
        in sql
    )


def test_copy_source_columns(config, table):

    sql = build_copy_sql(
        config, table, CHECKSUM, RUN_ID
    )

    assert "t.$1" in sql

    assert "t.$2" in sql


def test_copy_lineage_columns(config, table):

    sql = build_copy_sql(
        config, table, CHECKSUM, RUN_ID
    )

    for column in (
        "INGEST_SOURCE_FILE",
        "INGEST_FILE_ROW_NUMBER",
        "INGEST_TIMESTAMP",
        "INGEST_RUN_ID",
    ):

        assert column in sql

    assert "METADATA$FILENAME" in sql

    assert "METADATA$FILE_ROW_NUMBER" in sql

    assert "METADATA$START_SCAN_TIME" in sql

    assert RUN_ID in sql


def test_copy_file_selection(config, table):

    sql = build_copy_sql(
        config, table, CHECKSUM, RUN_ID
    )

    assert "FILES = ('organizations.csv.gz')" in sql

    assert CHECKSUM in sql


def test_copy_safety_options(config, table):

    sql = build_copy_sql(
        config, table, CHECKSUM, RUN_ID
    )

    assert "ON_ERROR = 'ABORT_STATEMENT'" in sql

    assert "FORCE = FALSE" in sql

    assert "PURGE = FALSE" in sql


def test_invalid_run_id(config, table):

    with pytest.raises(ValueError):

        build_copy_sql(
            config,
            table,
            CHECKSUM,
            "invalid",
        )


def test_target_record_count(mock_loader, table):

    loader, cursor = mock_loader

    cursor.fetchone.return_value = (10,)

    assert loader.get_record_count(table) == 10


def test_successful_copy(
    mock_loader,
    table,
    source_metadata,
    stage_metadata,
):

    loader, cursor = mock_loader

    cursor.fetchone.side_effect = [
        (0,),
        (10,),
        (10, 10, 0, 0),
    ]

    cursor.fetchall.return_value = [
        ("organizations.csv.gz", "LOADED", 10, 10, 0)
    ]

    result = loader.load_file(
        table,
        source_metadata,
        stage_metadata,
        RUN_ID,
    )

    assert result["ingestion_status"] == "SUCCESS"

    assert result["rows_loaded"] == 10

    assert result["count_difference"] == 0

    assert result["lineage_status"] == "PASS"


def test_reject_populated_target(
    mock_loader,
    table,
    source_metadata,
    stage_metadata,
):

    loader, cursor = mock_loader

    cursor.fetchone.return_value = (10,)

    with pytest.raises(
        RuntimeError,
        match="already contains",
    ):

        loader.load_file(
            table,
            source_metadata,
            stage_metadata,
            RUN_ID,
        )


def test_reject_empty_dataset(
    mock_loader,
    table,
    source_metadata,
    stage_metadata,
):

    loader, cursor = mock_loader

    source_metadata["empty_file"] = True

    with pytest.raises(
        ValueError,
        match="Empty datasets",
    ):

        loader.load_file(
            table,
            source_metadata,
            stage_metadata,
            RUN_ID,
        )

    cursor.execute.assert_not_called()


def test_reject_baseline_dataset(
    mock_loader,
    table,
    source_metadata,
    stage_metadata,
):

    loader, cursor = mock_loader

    table["existing_baseline"] = True

    with pytest.raises(
        ValueError,
        match="Existing baseline",
    ):

        loader.load_file(
            table,
            source_metadata,
            stage_metadata,
            RUN_ID,
        )


def test_reject_unverified_stage(
    mock_loader,
    table,
    source_metadata,
    stage_metadata,
):

    loader, cursor = mock_loader

    stage_metadata["verification_status"] = "FAIL"

    with pytest.raises(
        ValueError,
        match="Stage verification",
    ):

        loader.load_file(
            table,
            source_metadata,
            stage_metadata,
            RUN_ID,
        )


def test_reject_checksum_mismatch(
    mock_loader,
    table,
    source_metadata,
    stage_metadata,
):

    loader, cursor = mock_loader

    stage_metadata["source_sha256"] = "b" * 64

    with pytest.raises(
        ValueError,
        match="metadata do not match",
    ):

        loader.load_file(
            table,
            source_metadata,
            stage_metadata,
            RUN_ID,
        )


def test_copy_count_mismatch(
    mock_loader,
    table,
    source_metadata,
    stage_metadata,
):

    loader, cursor = mock_loader

    cursor.fetchone.return_value = (0,)

    cursor.fetchall.return_value = [
        ("organizations.csv.gz", "LOADED", 10, 9, 0)
    ]

    with pytest.raises(
        RuntimeError,
        match="COPY reconciliation failed",
    ):

        loader.load_file(
            table,
            source_metadata,
            stage_metadata,
            RUN_ID,
        )


def test_target_count_mismatch(
    mock_loader,
    table,
    source_metadata,
    stage_metadata,
):

    loader, cursor = mock_loader

    cursor.fetchone.side_effect = [
        (0,),
        (9,),
    ]

    cursor.fetchall.return_value = [
        ("organizations.csv.gz", "LOADED", 10, 10, 0)
    ]

    with pytest.raises(
        RuntimeError,
        match="Target count mismatch",
    ):

        loader.load_file(
            table,
            source_metadata,
            stage_metadata,
            RUN_ID,
        )


def test_lineage_validation_failure(
    mock_loader,
    table,
):

    loader, cursor = mock_loader

    cursor.fetchone.return_value = (
        10, 9, 1, 0
    )

    with pytest.raises(
        RuntimeError,
        match="Lineage validation failed",
    ):

        loader.verify_lineage(
            table,
            RUN_ID,
            "organizations.csv.gz",
            10,
        )


def test_copy_status_failure(
    mock_loader,
    table,
    source_metadata,
    stage_metadata,
):

    loader, cursor = mock_loader

    cursor.fetchone.return_value = (0,)

    cursor.fetchall.return_value = [
        ("organizations.csv.gz", "LOAD_FAILED", 10, 0, 1)
    ]

    with pytest.raises(
        RuntimeError,
        match="COPY status",
    ):

        loader.load_file(
            table,
            source_metadata,
            stage_metadata,
            RUN_ID,
        )