"""Persistent audit logging for HealthLens ingestion pipelines."""

import hashlib
from pathlib import Path
from uuid import uuid4

from snowflake.connector import SnowflakeConnection


AUDIT_SCHEMA = "HEALTHLENS_DB.AUDIT"

RUN_STATUSES = {
    "SUCCESS",
    "PARTIAL",
    "FAILED",
}

DATASET_STATUSES = {
    "SUCCESS",
    "FAILED",
    "SKIPPED",
    "EMPTY",
}

QUALITY_STATUSES = {
    "PASS",
    "FAIL",
}


def calculate_file_sha256(file_path: Path) -> str:
    """Calculate the SHA-256 checksum of a source file."""

    checksum = hashlib.sha256()

    with file_path.open("rb") as source_file:

        for chunk in iter(
            lambda: source_file.read(1024 * 1024),
            b"",
        ):
            checksum.update(chunk)

    return checksum.hexdigest()


class AuditLogger:
    """Write ingestion metrics to Snowflake audit tables.

    Transaction boundaries are managed by the caller.
    This class does not commit or close the connection.
    """

    def __init__(
        self,
        connection: SnowflakeConnection,
    ) -> None:

        self.connection = connection

    def _execute(
        self,
        sql: str,
        parameters: tuple,
    ) -> None:
        """Execute a parameterized audit statement."""

        with self.connection.cursor() as cursor:

            cursor.execute(sql, parameters)

            if cursor.rowcount != 1:
                raise RuntimeError(
                    "Expected exactly one affected audit row. "
                    f"Actual: {cursor.rowcount}"
                )

    def start_run(
        self,
        pipeline_name: str,
        dataset_version: str,
        total_datasets: int,
    ) -> str:
        """Create a new pipeline execution record."""

        run_id = str(uuid4())

        sql = f"""
            INSERT INTO {AUDIT_SCHEMA}.INGESTION_RUNS
            (
                RUN_ID,
                PIPELINE_NAME,
                DATASET_VERSION,
                STATUS,
                TOTAL_DATASETS
            )
            VALUES (%s, %s, %s, %s, %s)
        """

        self._execute(
            sql,
            (
                run_id,
                pipeline_name,
                dataset_version,
                "RUNNING",
                total_datasets,
            ),
        )

        return run_id

    def finish_run(
        self,
        run_id: str,
        status: str,
        successful_datasets: int,
        failed_datasets: int,
        skipped_datasets: int,
        empty_datasets: int,
        total_source_records: int,
        total_target_records: int,
        total_records_loaded: int,
        error_message: str | None = None,
    ) -> None:
        """Finalize a pipeline execution record."""

        if status not in RUN_STATUSES:
            raise ValueError(
                f"Invalid pipeline status: {status}"
            )

        sql = f"""
            UPDATE {AUDIT_SCHEMA}.INGESTION_RUNS
            SET
                STATUS = %s,
                SUCCESSFUL_DATASETS = %s,
                FAILED_DATASETS = %s,
                SKIPPED_DATASETS = %s,
                EMPTY_DATASETS = %s,
                TOTAL_SOURCE_RECORDS = %s,
                TOTAL_TARGET_RECORDS = %s,
                TOTAL_RECORDS_LOADED = %s,
                ERROR_MESSAGE = %s,
                END_TIME = CURRENT_TIMESTAMP(),
                UPDATED_AT = CURRENT_TIMESTAMP()
            WHERE RUN_ID = %s
              AND STATUS = 'RUNNING'
        """

        self._execute(
            sql,
            (
                status,
                successful_datasets,
                failed_datasets,
                skipped_datasets,
                empty_datasets,
                total_source_records,
                total_target_records,
                total_records_loaded,
                error_message,
                run_id,
            ),
        )

    def start_dataset(
        self,
        run_id: str,
        load_order: int,
        source_file: Path,
        target_database: str,
        target_schema: str,
        target_table: str,
        source_record_count: int,
        target_count_before: int,
    ) -> str:
        """Register the beginning of a dataset execution."""

        detail_id = str(uuid4())

        file_size = source_file.stat().st_size

        file_checksum = calculate_file_sha256(
            source_file
        )

        sql = f"""
            INSERT INTO {AUDIT_SCHEMA}.INGESTION_DETAILS
            (
                DETAIL_ID,
                RUN_ID,
                LOAD_ORDER,
                SOURCE_FILE,
                SOURCE_FILE_SIZE,
                SOURCE_FILE_SHA256,
                TARGET_DATABASE,
                TARGET_SCHEMA,
                TARGET_TABLE,
                SOURCE_RECORD_COUNT,
                TARGET_COUNT_BEFORE,
                INGESTION_STATUS
            )
            VALUES
            (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s
            )
        """

        self._execute(
            sql,
            (
                detail_id,
                run_id,
                load_order,
                source_file.name,
                file_size,
                file_checksum,
                target_database,
                target_schema,
                target_table,
                source_record_count,
                target_count_before,
                "RUNNING",
            ),
        )

        return detail_id

    def finish_dataset(
        self,
        detail_id: str,
        ingestion_status: str,
        source_record_count: int,
        target_count_after: int | None,
        rows_parsed: int = 0,
        rows_loaded: int = 0,
        error_count: int = 0,
        stage_file: str | None = None,
        copy_query_id: str | None = None,
        error_message: str | None = None,
    ) -> None:
        """Finalize dataset metrics and reconciliation."""

        if ingestion_status not in DATASET_STATUSES:
            raise ValueError(
                f"Invalid dataset status: "
                f"{ingestion_status}"
            )

        count_difference = None

        if target_count_after is not None:

            count_difference = (
                target_count_after - source_record_count
            )

        if ingestion_status == "FAILED":
            reconciliation_status = "FAIL"

        elif count_difference is None:
            reconciliation_status = "NOT_RUN"

        elif count_difference == 0:
            reconciliation_status = "PASS"

        else:
            reconciliation_status = "FAIL"

        sql = f"""
            UPDATE {AUDIT_SCHEMA}.INGESTION_DETAILS
            SET
                STAGE_FILE = %s,
                ROWS_PARSED = %s,
                ROWS_LOADED = %s,
                TARGET_COUNT_AFTER = %s,
                COUNT_DIFFERENCE = %s,
                ERROR_COUNT = %s,
                INGESTION_STATUS = %s,
                RECONCILIATION_STATUS = %s,
                COPY_QUERY_ID = %s,
                ERROR_MESSAGE = %s,
                END_TIME = CURRENT_TIMESTAMP(),
                UPDATED_AT = CURRENT_TIMESTAMP()
            WHERE DETAIL_ID = %s
              AND INGESTION_STATUS = 'RUNNING'
        """

        self._execute(
            sql,
            (
                stage_file,
                rows_parsed,
                rows_loaded,
                target_count_after,
                count_difference,
                error_count,
                ingestion_status,
                reconciliation_status,
                copy_query_id,
                error_message,
                detail_id,
            ),
        )

    def log_quality_result(
        self,
        run_id: str,
        table_name: str,
        check_name: str,
        check_type: str,
        status: str,
        expected_value: str | None = None,
        actual_value: str | None = None,
        failed_record_count: int | None = None,
        detail_id: str | None = None,
        column_name: str | None = None,
        validation_message: str | None = None,
    ) -> str:
        """Persist an individual data quality result."""

        if status not in QUALITY_STATUSES:
            raise ValueError(
                f"Invalid quality status: {status}"
            )

        validation_id = str(uuid4())

        sql = f"""
            INSERT INTO {AUDIT_SCHEMA}.DATA_QUALITY_RESULTS
            (
                VALIDATION_ID,
                RUN_ID,
                DETAIL_ID,
                TABLE_NAME,
                COLUMN_NAME,
                CHECK_NAME,
                CHECK_TYPE,
                EXPECTED_VALUE,
                ACTUAL_VALUE,
                FAILED_RECORD_COUNT,
                STATUS,
                VALIDATION_MESSAGE
            )
            VALUES
            (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s
            )
        """

        self._execute(
            sql,
            (
                validation_id,
                run_id,
                detail_id,
                table_name,
                column_name,
                check_name,
                check_type,
                expected_value,
                actual_value,
                failed_record_count,
                status,
                validation_message,
            ),
        )

        return validation_id