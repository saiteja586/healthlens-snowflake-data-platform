"""Unit tests for HealthLens Snowflake stage management."""

from unittest.mock import MagicMock

import pytest

from scripts.stage_manager import (
    StageManager,
    build_stage_reference,
    build_stage_directory,
    build_put_sql,
)

from scripts.audit_logger import calculate_file_sha256


@pytest.fixture
def config():

    return {
        "snowflake": {
            "database": "HEALTHLENS_DB",
            "schema": "RAW",
            "stage": "SYNTHEA_STAGE",
        }
    }


@pytest.fixture
def mock_stage(config):

    connection = MagicMock()

    cursor = MagicMock()

    connection.cursor.return_value = cursor

    cursor.__enter__.return_value = cursor

    cursor.sfqid = "test-query-id"

    return StageManager(connection, config), cursor


@pytest.fixture
def source_metadata(tmp_path):

    source_file = tmp_path / "organizations.csv"

    source_file.write_text(
        "ID,NAME\n1,Hospital\n",
        encoding="utf-8",
    )

    return {
        "table_name": "ORGANIZATIONS",
        "file_path": str(source_file),
        "file_sha256": calculate_file_sha256(
            source_file
        ),
        "record_count": 1,
        "empty_file": False,
        "status": "PASS",
    }


def test_stage_reference(config):

    assert build_stage_reference(config) == (
        '@"HEALTHLENS_DB"."RAW"."SYNTHEA_STAGE"'
    )


def test_stage_directory():

    checksum = "a" * 64

    assert build_stage_directory(
        "ORGANIZATIONS",
        checksum,
    ) == (
        "historical/synthea_apr2020/"
        f"organizations/{checksum}/"
    )


def test_invalid_checksum():

    with pytest.raises(
        ValueError,
        match="Invalid SHA-256",
    ):

        build_stage_directory(
            "ORGANIZATIONS",
            "invalid",
        )


def test_invalid_table_name():

    with pytest.raises(
        ValueError,
        match="Invalid table name",
    ):

        build_stage_directory(
            "ORGANIZATIONS;DROP",
            "a" * 64,
        )


def test_put_sql(tmp_path):

    sql = build_put_sql(
        tmp_path / "organizations.csv",
        '@"HEALTHLENS_DB"."RAW"."SYNTHEA_STAGE"',
        "historical/test/",
    )

    assert sql.startswith("PUT 'file://")

    assert "organizations.csv" in sql

    assert "AUTO_COMPRESS = TRUE" in sql

    assert "SOURCE_COMPRESSION = NONE" in sql

    assert "OVERWRITE = FALSE" in sql

    assert "PARALLEL = 4" in sql


def test_list_files(mock_stage):

    manager, cursor = mock_stage

    cursor.fetchall.return_value = [
        (
            "synthea_stage/historical/test/file.csv.gz",
            100,
            "example-md5",
            "2026-12-10",
        )
    ]

    files = manager.list_files(
        "historical/test/"
    )

    assert len(files) == 1

    assert files[0]["size_bytes"] == 100


def test_verify_staged_file(mock_stage):

    manager, cursor = mock_stage

    cursor.fetchall.return_value = [
        (
            "synthea_stage/historical/test/file.csv.gz",
            100,
            "example-md5",
            "2026-12-10",
        )
    ]

    result = manager.verify_staged_file(
        "historical/test/",
        "file.csv.gz",
    )

    assert result["size_bytes"] == 100


def test_missing_staged_file(mock_stage):

    manager, cursor = mock_stage

    cursor.fetchall.return_value = []

    with pytest.raises(
        RuntimeError,
        match="Expected exactly one staged file",
    ):

        manager.verify_staged_file(
            "historical/test/",
            "file.csv.gz",
        )


def test_empty_staged_file(mock_stage):

    manager, cursor = mock_stage

    cursor.fetchall.return_value = [
        (
            "synthea_stage/historical/test/file.csv.gz",
            0,
            None,
            "2026-12-10",
        )
    ]

    with pytest.raises(
        RuntimeError,
        match="Staged file is empty",
    ):

        manager.verify_staged_file(
            "historical/test/",
            "file.csv.gz",
        )


def test_successful_upload(
    mock_stage,
    source_metadata,
):

    manager, cursor = mock_stage

    directory = build_stage_directory(
        "ORGANIZATIONS",
        source_metadata["file_sha256"],
    )

    cursor.fetchall.side_effect = [
        [
            (
                "organizations.csv",
                "organizations.csv.gz",
                100,
                80,
                "NONE",
                "GZIP",
                "UPLOADED",
                "",
            )
        ],
        [
            (
                f"synthea_stage/{directory}"
                "organizations.csv.gz",
                80,
                "example-md5",
                "2026-12-10",
            )
        ],
    ]

    result = manager.upload_file(
        source_metadata
    )

    assert result["upload_status"] == "UPLOADED"

    assert result["verification_status"] == "PASS"

    assert result["source_record_count"] == 1

    assert result["put_query_id"] == "test-query-id"


def test_skipped_upload(
    mock_stage,
    source_metadata,
):

    manager, cursor = mock_stage

    directory = build_stage_directory(
        "ORGANIZATIONS",
        source_metadata["file_sha256"],
    )

    cursor.fetchall.side_effect = [
        [
            (
                "organizations.csv",
                "organizations.csv.gz",
                100,
                0,
                "NONE",
                "GZIP",
                "SKIPPED",
                "File already exists",
            )
        ],
        [
            (
                f"synthea_stage/{directory}"
                "organizations.csv.gz",
                80,
                "example-md5",
                "2026-12-10",
            )
        ],
    ]

    result = manager.upload_file(
        source_metadata
    )

    assert result["upload_status"] == "SKIPPED"

    assert result["verification_status"] == "PASS"


def test_failed_upload(
    mock_stage,
    source_metadata,
):

    manager, cursor = mock_stage

    cursor.fetchall.return_value = [
        (
            "organizations.csv",
            "organizations.csv.gz",
            100,
            0,
            "NONE",
            "GZIP",
            "ERROR",
            "Upload failed",
        )
    ]

    with pytest.raises(
        RuntimeError,
        match="PUT failed",
    ):

        manager.upload_file(
            source_metadata
        )


def test_reject_empty_dataset(
    mock_stage,
    source_metadata,
):

    manager, cursor = mock_stage

    source_metadata["empty_file"] = True

    with pytest.raises(
        ValueError,
        match="Empty datasets",
    ):

        manager.upload_file(
            source_metadata
        )

    cursor.execute.assert_not_called()


def test_reject_unvalidated_dataset(
    mock_stage,
    source_metadata,
):

    manager, cursor = mock_stage

    source_metadata["status"] = "FAIL"

    with pytest.raises(
        ValueError,
        match="Source validation must pass",
    ):

        manager.upload_file(
            source_metadata
        )

    cursor.execute.assert_not_called()


def test_reject_changed_source(
    mock_stage,
    source_metadata,
):

    manager, cursor = mock_stage

    source_metadata["file_sha256"] = "a" * 64

    with pytest.raises(
        RuntimeError,
        match="Source file changed",
    ):

        manager.upload_file(
            source_metadata
        )

    cursor.execute.assert_not_called()