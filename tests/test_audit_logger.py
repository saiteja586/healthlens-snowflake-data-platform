"""Unit tests for HealthLens persistent audit logging."""

import hashlib
from unittest.mock import MagicMock
from uuid import UUID

import pytest

from scripts.audit_logger import (
    AuditLogger,
    calculate_file_sha256,
)


@pytest.fixture
def mock_audit():
    """Provide a mocked Snowflake audit connection."""

    connection = MagicMock()

    cursor = MagicMock()

    cursor.__enter__.return_value = cursor

    cursor.rowcount = 1

    connection.cursor.return_value = cursor

    return AuditLogger(connection), cursor


def test_file_checksum(tmp_path):

    source_file = tmp_path / "sample.csv"

    content = b"ID,NAME\n1,TEST\n"

    source_file.write_bytes(content)

    expected = hashlib.sha256(content).hexdigest()

    assert calculate_file_sha256(source_file) == expected


def test_checksum_changes_when_file_changes(tmp_path):

    source_file = tmp_path / "sample.csv"

    source_file.write_bytes(b"original")

    original_checksum = calculate_file_sha256(source_file)

    source_file.write_bytes(b"modified")

    modified_checksum = calculate_file_sha256(source_file)

    assert original_checksum != modified_checksum


def test_missing_source_file(tmp_path):

    with pytest.raises(FileNotFoundError):

        calculate_file_sha256(
            tmp_path / "missing.csv"
        )


def test_start_run(mock_audit):

    audit, cursor = mock_audit

    run_id = audit.start_run(
        pipeline_name="TEST_PIPELINE",
        dataset_version="TEST_VERSION",
        total_datasets=16,
    )

    assert str(UUID(run_id)) == run_id

    sql, parameters = cursor.execute.call_args.args

    assert "INSERT INTO" in sql
    assert "INGESTION_RUNS" in sql

    assert parameters == (
        run_id,
        "TEST_PIPELINE",
        "TEST_VERSION",
        "RUNNING",
        16,
    )


def test_finish_run(mock_audit):

    audit, cursor = mock_audit

    audit.finish_run(
        run_id="test-run",
        status="SUCCESS",
        successful_datasets=14,
        failed_datasets=0,
        skipped_datasets=1,
        empty_datasets=1,
        total_source_records=471836,
        total_target_records=471836,
        total_records_loaded=470665,
    )

    sql, parameters = cursor.execute.call_args.args

    assert "UPDATE" in sql
    assert "INGESTION_RUNS" in sql

    assert parameters == (
        "SUCCESS",
        14,
        0,
        1,
        1,
        471836,
        471836,
        470665,
        None,
        "test-run",
    )


def test_invalid_run_status(mock_audit):

    audit, cursor = mock_audit

    with pytest.raises(ValueError):

        audit.finish_run(
            run_id="test-run",
            status="INVALID",
            successful_datasets=0,
            failed_datasets=0,
            skipped_datasets=0,
            empty_datasets=0,
            total_source_records=0,
            total_target_records=0,
            total_records_loaded=0,
        )

    cursor.execute.assert_not_called()


def test_start_dataset(mock_audit, tmp_path):

    audit, cursor = mock_audit

    source_file = tmp_path / "patients.csv"

    source_file.write_bytes(b"ID\n123\n")

    detail_id = audit.start_dataset(
        run_id="test-run",
        load_order=1,
        source_file=source_file,
        target_database="HEALTHLENS_DB",
        target_schema="RAW",
        target_table="PATIENTS",
        source_record_count=1,
        target_count_before=0,
    )

    assert str(UUID(detail_id)) == detail_id

    sql, parameters = cursor.execute.call_args.args

    assert "INGESTION_DETAILS" in sql

    assert parameters[0] == detail_id
    assert parameters[1] == "test-run"
    assert parameters[3] == "patients.csv"

    assert parameters[4] == source_file.stat().st_size

    assert parameters[5] == calculate_file_sha256(
        source_file
    )

    assert parameters[-1] == "RUNNING"


def test_successful_dataset_reconciliation(mock_audit):

    audit, cursor = mock_audit

    audit.finish_dataset(
        detail_id="test-detail",
        ingestion_status="SUCCESS",
        source_record_count=100,
        target_count_after=100,
        rows_parsed=100,
        rows_loaded=100,
    )

    _, parameters = cursor.execute.call_args.args

    assert parameters[3] == 100
    assert parameters[4] == 0
    assert parameters[6] == "SUCCESS"
    assert parameters[7] == "PASS"


def test_dataset_count_mismatch(mock_audit):

    audit, cursor = mock_audit

    audit.finish_dataset(
        detail_id="test-detail",
        ingestion_status="FAILED",
        source_record_count=100,
        target_count_after=99,
        error_message="Count mismatch",
    )

    _, parameters = cursor.execute.call_args.args

    assert parameters[4] == -1
    assert parameters[6] == "FAILED"
    assert parameters[7] == "FAIL"


def test_empty_dataset(mock_audit):

    audit, cursor = mock_audit

    audit.finish_dataset(
        detail_id="test-detail",
        ingestion_status="EMPTY",
        source_record_count=0,
        target_count_after=0,
    )

    _, parameters = cursor.execute.call_args.args

    assert parameters[4] == 0
    assert parameters[6] == "EMPTY"
    assert parameters[7] == "PASS"


def test_skipped_dataset(mock_audit):

    audit, cursor = mock_audit

    audit.finish_dataset(
        detail_id="test-detail",
        ingestion_status="SKIPPED",
        source_record_count=1171,
        target_count_after=1171,
        rows_loaded=0,
    )

    _, parameters = cursor.execute.call_args.args

    assert parameters[2] == 0
    assert parameters[4] == 0
    assert parameters[6] == "SKIPPED"
    assert parameters[7] == "PASS"


def test_invalid_dataset_status(mock_audit):

    audit, cursor = mock_audit

    with pytest.raises(ValueError):

        audit.finish_dataset(
            detail_id="test-detail",
            ingestion_status="INVALID",
            source_record_count=100,
            target_count_after=100,
        )

    cursor.execute.assert_not_called()


def test_log_quality_result(mock_audit):

    audit, cursor = mock_audit

    validation_id = audit.log_quality_result(
        run_id="test-run",
        detail_id="test-detail",
        table_name="PATIENTS",
        column_name="ID",
        check_name="Duplicate patient IDs",
        check_type="PRIMARY_KEY",
        expected_value="0",
        actual_value="0",
        failed_record_count=0,
        status="PASS",
    )

    assert str(UUID(validation_id)) == validation_id

    sql, parameters = cursor.execute.call_args.args

    assert "DATA_QUALITY_RESULTS" in sql

    assert parameters[0] == validation_id
    assert parameters[1] == "test-run"
    assert parameters[2] == "test-detail"
    assert parameters[3] == "PATIENTS"
    assert parameters[10] == "PASS"


def test_invalid_quality_status(mock_audit):

    audit, cursor = mock_audit

    with pytest.raises(ValueError):

        audit.log_quality_result(
            run_id="test-run",
            table_name="PATIENTS",
            check_name="Record count",
            check_type="COUNT",
            status="INVALID",
        )

    cursor.execute.assert_not_called()


def test_unexpected_affected_rows(mock_audit):

    audit, cursor = mock_audit

    cursor.rowcount = 0

    with pytest.raises(
        RuntimeError,
        match="Expected exactly one affected audit row",
    ):

        audit.start_run(
            pipeline_name="TEST",
            dataset_version="TEST",
            total_datasets=1,
        )