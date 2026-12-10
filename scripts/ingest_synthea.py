"""Orchestrate HealthLens historical Synthea ingestion."""

import argparse
import logging
from pathlib import Path

from scripts.audit_logger import (
    AuditLogger,
    calculate_file_sha256,
)

from scripts.generate_raw_tables import (
    DEFAULT_CONFIG,
    load_config,
)

from scripts.snowflake_connection import get_connection
from scripts.source_validator import validate_all_sources
from scripts.stage_manager import StageManager
from scripts.copy_loader import CopyLoader


LOGGER = logging.getLogger(__name__)


def verify_previous_load(
    connection,
    loader,
    table,
    metadata,
):
    """Verify a populated table against previous ingestion history."""

    with connection.cursor() as cursor:

        cursor.execute(
            """
            SELECT
                RUN_ID,
                STAGE_FILE
            FROM HEALTHLENS_DB.AUDIT.INGESTION_DETAILS
            WHERE TARGET_DATABASE = %s
              AND TARGET_SCHEMA = %s
              AND TARGET_TABLE = %s
              AND SOURCE_FILE_SHA256 = %s
              AND SOURCE_RECORD_COUNT = %s
              AND TARGET_COUNT_AFTER = %s
              AND INGESTION_STATUS = 'SUCCESS'
              AND RECONCILIATION_STATUS = 'PASS'
            ORDER BY END_TIME DESC
            LIMIT 1
            """,
            (
                loader.config["snowflake"]["database"],
                loader.config["snowflake"]["schema"],
                table["table_name"],
                metadata["file_sha256"],
                metadata["record_count"],
                metadata["record_count"],
            ),
        )

        previous = cursor.fetchone()

    if previous is None:

        raise RuntimeError(
            f"{table['table_name']}: populated target "
            "has no matching successful ingestion history."
        )

    previous_run_id, stage_file = previous

    loader.verify_lineage(
        table=table,
        run_id=previous_run_id,
        stage_file=stage_file,
        expected_count=metadata["record_count"],
    )

    return stage_file


def build_ingestion_plan(
    connection,
    config,
    metadata_by_table,
):
    """Determine which datasets must be loaded or skipped."""

    loader = CopyLoader(connection, config)

    plan = []

    for table in sorted(
        config["tables"],
        key=lambda item: item["load_order"],
    ):

        name = table["table_name"]

        metadata = metadata_by_table[name]

        source_count = metadata["record_count"]

        target_count = loader.get_record_count(table)

        stage_file = None

        if table["existing_baseline"]:

            if target_count != source_count:

                raise RuntimeError(
                    f"{name}: baseline count mismatch."
                )

            action = "SKIPPED"

        elif metadata["empty_file"]:

            if target_count != 0:

                raise RuntimeError(
                    f"{name}: empty source has "
                    "a populated target."
                )

            action = "EMPTY"

        elif target_count == 0:

            action = "LOAD"

        elif target_count == source_count:

            stage_file = verify_previous_load(
                connection,
                loader,
                table,
                metadata,
            )

            action = "SKIPPED"

        else:

            raise RuntimeError(
                f"{name}: unexpected target count "
                f"{target_count}."
            )

        plan.append({
            "table": table,
            "metadata": metadata,
            "target_count": target_count,
            "action": action,
            "stage_file": stage_file,
        })

        print(
            f"{action:<8} | {name:<20} "
            f"| Source: {source_count:>7,} "
            f"| Target: {target_count:>7,}"
        )

    return plan


def execute_ingestion(
    connection,
    config,
    metadata_by_table,
):
    """Upload and ingest all required historical datasets."""

    loader = CopyLoader(connection, config)

    manager = StageManager(connection, config)

    audit = AuditLogger(connection)

    settings = config["snowflake"]

    print("\n--- Historical Ingestion Plan ---\n")

    plan = build_ingestion_plan(
        connection,
        config,
        metadata_by_table,
    )

    # Upload all required files before opening
    # the database ingestion transaction.

    print("\n--- Stage Uploads ---\n")

    for item in plan:

        if item["action"] == "LOAD":

            stage_metadata = manager.upload_file(
                item["metadata"]
            )

            item["stage_metadata"] = stage_metadata

            print(
                f"{stage_metadata['upload_status']} | "
                f"{item['table']['table_name']}"
            )

    counters = {
        "successful": 0,
        "skipped": 0,
        "empty": 0,
        "source_records": 0,
        "target_records": 0,
        "rows_loaded": 0,
    }

    connection.autocommit(False)

    try:

        with connection.cursor() as cursor:

            cursor.execute("BEGIN TRANSACTION")

        run_id = audit.start_run(
            pipeline_name="HEALTHLENS_HISTORICAL_INGESTION",
            dataset_version=config["dataset_version"],
            total_datasets=len(plan),
        )

        print("\n--- Historical Ingestion ---\n")

        for item in plan:

            table = item["table"]

            metadata = item["metadata"]

            name = table["table_name"]

            source_file = Path(metadata["file_path"])

            source_count = metadata["record_count"]

            action = item["action"]

            before_count = loader.get_record_count(table)

            if before_count != item["target_count"]:

                raise RuntimeError(
                    f"{name}: target changed after planning."
                )

            if (
                calculate_file_sha256(source_file)
                != metadata["file_sha256"]
            ):

                raise RuntimeError(
                    f"{name}: source changed after validation."
                )

            detail_id = audit.start_dataset(
                run_id=run_id,
                load_order=table["load_order"],
                source_file=source_file,
                target_database=settings["database"],
                target_schema=settings["schema"],
                target_table=name,
                source_record_count=source_count,
                target_count_before=before_count,
            )

            rows_parsed = 0
            rows_loaded = 0
            copy_query_id = None
            stage_file = item["stage_file"]

            if action == "LOAD":

                result = loader.load_file(
                    table=table,
                    source_metadata=metadata,
                    stage_metadata=item["stage_metadata"],
                    run_id=run_id,
                )

                rows_parsed = result["rows_parsed"]

                rows_loaded = result["rows_loaded"]

                copy_query_id = result["copy_query_id"]

                stage_file = result["stage_file"]

                status = "SUCCESS"

                counters["successful"] += 1

                audit.log_quality_result(
                    run_id=run_id,
                    detail_id=detail_id,
                    table_name=name,
                    check_name="Ingestion lineage completeness",
                    check_type="LINEAGE",
                    expected_value="PASS",
                    actual_value="PASS",
                    failed_record_count=0,
                    status="PASS",
                )

            elif action == "SKIPPED":

                status = "SKIPPED"

                counters["skipped"] += 1

            else:

                status = "EMPTY"

                counters["empty"] += 1

            after_count = loader.get_record_count(table)

            if after_count != source_count:

                raise RuntimeError(
                    f"{name}: reconciliation failed. "
                    f"Source={source_count}, "
                    f"Target={after_count}"
                )

            audit.finish_dataset(
                detail_id=detail_id,
                ingestion_status=status,
                source_record_count=source_count,
                target_count_after=after_count,
                rows_parsed=rows_parsed,
                rows_loaded=rows_loaded,
                error_count=0,
                stage_file=stage_file,
                copy_query_id=copy_query_id,
            )

            audit.log_quality_result(
                run_id=run_id,
                detail_id=detail_id,
                table_name=name,
                check_name="Source-to-target record count",
                check_type="COUNT",
                expected_value=str(source_count),
                actual_value=str(after_count),
                failed_record_count=0,
                status="PASS",
            )

            counters["source_records"] += source_count

            counters["target_records"] += after_count

            counters["rows_loaded"] += rows_loaded

            print(
                f"{status:<8} | {name:<20} "
                f"| Source: {source_count:>7,} "
                f"| Target: {after_count:>7,} "
                f"| Loaded: {rows_loaded:>7,}"
            )

        audit.finish_run(
            run_id=run_id,
            status="SUCCESS",
            successful_datasets=counters["successful"],
            failed_datasets=0,
            skipped_datasets=counters["skipped"],
            empty_datasets=counters["empty"],
            total_source_records=counters["source_records"],
            total_target_records=counters["target_records"],
            total_records_loaded=counters["rows_loaded"],
        )

        connection.commit()

    except Exception:

        connection.rollback()

        print(
            "\nHistorical ingestion transaction rolled back."
        )

        raise

    print("\n--- Historical Ingestion Summary ---\n")

    print("Run ID:", run_id)

    print("Configured datasets:", len(plan))

    print("Successful datasets:", counters["successful"])

    print("Skipped datasets:", counters["skipped"])

    print("Empty datasets:", counters["empty"])

    print("Failed datasets: 0")

    print("Total source records:", counters["source_records"])

    print("Total target records:", counters["target_records"])

    print("New records loaded:", counters["rows_loaded"])

    print(
        "Count difference:",
        counters["target_records"]
        - counters["source_records"],
    )

    print("\nTransaction: COMMITTED")

    print("Historical ingestion: PASS")


def main():

    parser = argparse.ArgumentParser(
        description="Execute HealthLens historical ingestion."
    )

    parser.add_argument(
        "--commit",
        action="store_true",
        required=True,
        help="Commit the historical ingestion transaction.",
    )

    parser.parse_args()

    try:

        config = load_config(DEFAULT_CONFIG)

        validation = validate_all_sources(config)

        if validation["status"] != "PASS":

            raise RuntimeError(
                "Source validation failed."
            )

        metadata_by_table = {
            item["table_name"]: item
            for item in validation["datasets"]
        }

        with get_connection() as connection:

            execute_ingestion(
                connection,
                config,
                metadata_by_table,
            )

        return 0

    except Exception:

        LOGGER.exception(
            "Historical ingestion failed."
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(main())