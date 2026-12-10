"""Load validated HealthLens stage files into Snowflake."""

import argparse
import logging
from pathlib import Path
from uuid import UUID

from scripts.audit_logger import AuditLogger

from scripts.generate_raw_tables import (
    PROJECT_ROOT,
    DEFAULT_CONFIG,
    LINEAGE_COLUMNS,
    load_config,
    qualified_table_name,
    quote_identifier,
)

from scripts.snowflake_connection import get_connection

from scripts.source_validator import validate_source_file

from scripts.stage_manager import (
    StageManager,
    build_stage_reference,
    build_stage_directory,
)


LOGGER = logging.getLogger(__name__)


def build_copy_sql(
    config: dict,
    table: dict,
    checksum: str,
    run_id: str,
) -> str:
    """Generate lineage-aware COPY INTO SQL."""

    run_id = str(UUID(run_id))

    settings = config["snowflake"]

    target = qualified_table_name(
        settings["database"],
        settings["schema"],
        table["table_name"],
    )

    stage = build_stage_reference(config)

    directory = build_stage_directory(
        table["table_name"],
        checksum,
    )

    staged_filename = table["file_name"] + ".gz"

    file_format = qualified_table_name(
        settings["database"],
        settings["schema"],
        settings["file_format"],
    )

    target_columns = [
        quote_identifier(column)
        for column in table["columns"]
    ]

    target_columns.extend(
        quote_identifier(column)
        for column in LINEAGE_COLUMNS
    )

    source_columns = [
        f"t.${position}"
        for position in range(
            1,
            len(table["columns"]) + 1,
        )
    ]

    source_columns.extend([
        "METADATA$FILENAME",
        "METADATA$FILE_ROW_NUMBER",
        "METADATA$START_SCAN_TIME",
        f"'{run_id}'",
    ])

    columns_sql = ",\n        ".join(
        target_columns
    )

    source_sql = ",\n        ".join(
        source_columns
    )

    return f"""
COPY INTO {target}
(
        {columns_sql}
)
FROM
(
    SELECT
        {source_sql}
    FROM {stage}/{directory} t
)
FILES = ('{staged_filename}')
FILE_FORMAT = (
    FORMAT_NAME = '{file_format}'
)
ON_ERROR = 'ABORT_STATEMENT'
FORCE = FALSE
PURGE = FALSE
"""


class CopyLoader:
    """Execute controlled historical data loads."""

    def __init__(self, connection, config: dict):

        self.connection = connection
        self.config = config

    def get_target(self, table: dict) -> str:

        settings = self.config["snowflake"]

        return qualified_table_name(
            settings["database"],
            settings["schema"],
            table["table_name"],
        )

    def get_record_count(self, table: dict) -> int:

        target = self.get_target(table)

        with self.connection.cursor() as cursor:

            cursor.execute(
                f"SELECT COUNT(*) FROM {target}"
            )

            return cursor.fetchone()[0]

    def verify_lineage(
        self,
        table: dict,
        run_id: str,
        stage_file: str,
        expected_count: int,
    ) -> None:
        """Verify lineage for newly loaded records."""

        target = self.get_target(table)

        with self.connection.cursor() as cursor:

            cursor.execute(
                f"""
                SELECT
                    COUNT(*),

                    COUNT(DISTINCT
                        INGEST_FILE_ROW_NUMBER),

                    COUNT_IF(
                        INGEST_SOURCE_FILE IS NULL
                        OR INGEST_FILE_ROW_NUMBER IS NULL
                        OR INGEST_TIMESTAMP IS NULL
                        OR INGEST_RUN_ID IS NULL
                    ),

                    COUNT_IF(
                        INGEST_SOURCE_FILE IS NULL
                        OR NOT (
                            INGEST_SOURCE_FILE = %s
                            OR ENDSWITH(
                                INGEST_SOURCE_FILE,
                                %s
                            )
                        )
                    )

                FROM {target}

                WHERE INGEST_RUN_ID = %s
                """,
                (
                    stage_file,
                    "/" + stage_file,
                    run_id,
                ),
            )

            total, unique_rows, missing, wrong_file = (
                cursor.fetchone()
            )

        if (
            total != expected_count
            or unique_rows != expected_count
            or (missing or 0) != 0
            or (wrong_file or 0) != 0
        ):

            raise RuntimeError(
                f"Lineage validation failed for "
                f"{table['table_name']}"
            )

    def load_file(
        self,
        table: dict,
        source_metadata: dict,
        stage_metadata: dict,
        run_id: str,
    ) -> dict:
        """Load one validated and staged source file."""

        table_name = table["table_name"]

        if source_metadata["status"] != "PASS":

            raise ValueError(
                "Source validation must pass before COPY"
            )

        if source_metadata["empty_file"]:

            raise ValueError(
                "Empty datasets must not be copied"
            )

        if table["existing_baseline"]:

            raise ValueError(
                "Existing baseline datasets "
                "must not be reloaded"
            )

        if (
            stage_metadata["verification_status"]
            != "PASS"
        ):

            raise ValueError(
                "Stage verification must pass before COPY"
            )

        checksum = source_metadata["file_sha256"]

        expected_stage_file = (
            build_stage_directory(
                table_name,
                checksum,
            )
            + table["file_name"]
            + ".gz"
        )

        if (
            source_metadata["table_name"] != table_name
            or source_metadata["file_name"]
            != table["file_name"]
            or stage_metadata["table_name"] != table_name
            or stage_metadata["source_sha256"] != checksum
            or stage_metadata["stage_file"]
            != expected_stage_file
            or stage_metadata["source_record_count"]
            != source_metadata["record_count"]
        ):

            raise ValueError(
                "Source and stage metadata do not match"
            )

        expected_count = (
            source_metadata["record_count"]
        )

        target_count_before = (
            self.get_record_count(table)
        )

        # Initial historical ingestion only.
        # Refuse to append to an existing populated table.

        if target_count_before != 0:

            raise RuntimeError(
                f"{table_name} already contains "
                f"{target_count_before} records. "
                "Historical COPY blocked to "
                "prevent duplicate loading."
            )

        copy_sql = build_copy_sql(
            self.config,
            table,
            checksum,
            run_id,
        )

        with self.connection.cursor() as cursor:

            cursor.execute(copy_sql)

            copy_query_id = cursor.sfqid

            column_names = [
                column[0].lower()
                for column in cursor.description
            ]

            copy_results = [
                dict(zip(column_names, row))
                for row in cursor.fetchall()
            ]

        if len(copy_results) != 1:

            raise RuntimeError(
                "Expected exactly one COPY result"
            )

        copy_result = copy_results[0]

        status = copy_result["status"].upper()

        rows_parsed = int(
            copy_result["rows_parsed"]
        )

        rows_loaded = int(
            copy_result["rows_loaded"]
        )

        errors_seen = int(
            copy_result["errors_seen"]
        )

        if status != "LOADED":

            raise RuntimeError(
                f"COPY status: {status}"
            )

        if (
            rows_parsed != expected_count
            or rows_loaded != expected_count
            or errors_seen != 0
        ):

            raise RuntimeError(
                f"COPY reconciliation failed "
                f"for {table_name}"
            )

        target_count_after = (
            self.get_record_count(table)
        )

        if target_count_after != expected_count:

            raise RuntimeError(
                f"Target count mismatch: "
                f"expected {expected_count}, "
                f"found {target_count_after}"
            )

        self.verify_lineage(
            table=table,
            run_id=run_id,
            stage_file=expected_stage_file,
            expected_count=expected_count,
        )

        return {
            "table_name": table_name,
            "source_record_count": expected_count,
            "target_count_before": target_count_before,
            "rows_parsed": rows_parsed,
            "rows_loaded": rows_loaded,
            "target_count_after": target_count_after,
            "count_difference": (
                target_count_after - expected_count
            ),
            "error_count": errors_seen,
            "stage_file": expected_stage_file,
            "copy_query_id": copy_query_id,
            "ingestion_status": "SUCCESS",
            "reconciliation_status": "PASS",
            "lineage_status": "PASS",
        }


def main() -> int:
    """Execute the first controlled historical load."""

    parser = argparse.ArgumentParser(
        description="Load a staged HealthLens dataset."
    )

    parser.add_argument(
        "--table",
        required=True,
        choices=["ORGANIZATIONS"],
    )

    parser.add_argument(
        "--commit",
        action="store_true",
        help="Commit the verified ingestion transaction.",
    )

    args = parser.parse_args()

    try:

        config = load_config(DEFAULT_CONFIG)

        settings = config["snowflake"]

        table = next(
            item
            for item in config["tables"]
            if item["table_name"] == args.table
        )

        source_file = (
            PROJECT_ROOT
            / config["source_directory"]
            / table["file_name"]
        )

        metadata = validate_source_file(
            source_file,
            table,
        )

        with get_connection() as connection:

            loader = CopyLoader(
                connection,
                config,
            )

            if loader.get_record_count(table) != 0:

                raise RuntimeError(
                    "Target is already populated. "
                    "No COPY executed."
                )

            manager = StageManager(
                connection,
                config,
            )

            stage_metadata = manager.upload_file(
                metadata
            )

            audit = AuditLogger(connection)

            connection.autocommit(False)

            try:

                with connection.cursor() as cursor:

                    cursor.execute("BEGIN TRANSACTION")

                run_id = audit.start_run(
                    pipeline_name=(
                        "HEALTHLENS_HISTORICAL_INGESTION"
                    ),
                    dataset_version=(
                        config["dataset_version"]
                    ),
                    total_datasets=1,
                )

                detail_id = audit.start_dataset(
                    run_id=run_id,
                    load_order=table["load_order"],
                    source_file=source_file,
                    target_database=settings["database"],
                    target_schema=settings["schema"],
                    target_table=table["table_name"],
                    source_record_count=(
                        metadata["record_count"]
                    ),
                    target_count_before=0,
                )

                result = loader.load_file(
                    table=table,
                    source_metadata=metadata,
                    stage_metadata=stage_metadata,
                    run_id=run_id,
                )

                audit.finish_dataset(
                    detail_id=detail_id,
                    ingestion_status="SUCCESS",
                    source_record_count=(
                        result["source_record_count"]
                    ),
                    target_count_after=(
                        result["target_count_after"]
                    ),
                    rows_parsed=result["rows_parsed"],
                    rows_loaded=result["rows_loaded"],
                    error_count=result["error_count"],
                    stage_file=result["stage_file"],
                    copy_query_id=result["copy_query_id"],
                )

                audit.log_quality_result(
                    run_id=run_id,
                    detail_id=detail_id,
                    table_name=table["table_name"],
                    check_name=(
                        "Source-to-target record count"
                    ),
                    check_type="COUNT",
                    expected_value=str(
                        result["source_record_count"]
                    ),
                    actual_value=str(
                        result["target_count_after"]
                    ),
                    failed_record_count=0,
                    status="PASS",
                )

                audit.log_quality_result(
                    run_id=run_id,
                    detail_id=detail_id,
                    table_name=table["table_name"],
                    check_name=(
                        "Ingestion lineage completeness"
                    ),
                    check_type="LINEAGE",
                    expected_value="PASS",
                    actual_value="PASS",
                    failed_record_count=0,
                    status="PASS",
                )

                audit.finish_run(
                    run_id=run_id,
                    status="SUCCESS",
                    successful_datasets=1,
                    failed_datasets=0,
                    skipped_datasets=0,
                    empty_datasets=0,
                    total_source_records=(
                        result["source_record_count"]
                    ),
                    total_target_records=(
                        result["target_count_after"]
                    ),
                    total_records_loaded=(
                        result["rows_loaded"]
                    ),
                )

                print("\n--- COPY Load Summary ---\n")

                print("Run ID:", run_id)

                for key, value in result.items():

                    print(f"{key}: {value}")

                if args.commit:

                    connection.commit()

                    print(
                        "\nTransaction: COMMITTED"
                    )

                else:

                    connection.rollback()

                    print(
                        "\nTransaction: ROLLED BACK"
                    )

                    remaining = (
                        loader.get_record_count(table)
                    )

                    if remaining != 0:

                        raise RuntimeError(
                            "Rollback verification failed"
                        )

                    print(
                        "Records after rollback:",
                        remaining,
                    )

                print(
                    "\nCOPY integration verification: PASS"
                )

                return 0

            except Exception:

                connection.rollback()

                raise

    except Exception:

        LOGGER.exception(
            "Historical COPY operation failed."
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(main())