"""Validate HealthLens source files before ingestion."""

import csv
import logging
from pathlib import Path

from scripts.audit_logger import calculate_file_sha256

from scripts.generate_raw_tables import (
    PROJECT_ROOT,
    DEFAULT_CONFIG,
    load_config,
)


LOGGER = logging.getLogger(__name__)


def validate_source_file(
    source_file: Path,
    table: dict,
) -> dict:
    """Validate CSV structure and collect ingestion metadata."""

    table_name = table["table_name"]

    expected_columns = table["columns"]

    if not source_file.is_file():

        raise FileNotFoundError(
            f"Source file not found: {source_file}"
        )

    file_size = source_file.stat().st_size

    file_checksum = calculate_file_sha256(
        source_file
    )

    record_count = 0

    with source_file.open(
        mode="r",
        encoding="utf-8-sig",
        newline="",
    ) as csv_file:

        reader = csv.reader(
            csv_file,
            strict=True,
        )

        header = next(reader, None)

        if header is None:

            raise ValueError(
                f"{table_name}: CSV header is missing"
            )

        actual_columns = [
            column.upper()
            for column in header
        ]

        if actual_columns != expected_columns:

            raise ValueError(
                f"{table_name}: CSV header mismatch. "
                f"Expected: {expected_columns}. "
                f"Actual: {actual_columns}"
            )

        expected_width = len(expected_columns)

        for row in reader:

            # Ignore completely blank CSV lines.
            if not row:
                continue

            if len(row) != expected_width:

                raise ValueError(
                    f"{table_name}: column count mismatch "
                    f"near line {reader.line_num}. "
                    f"Expected {expected_width}, "
                    f"found {len(row)}"
                )

            record_count += 1

    if record_count == 0 and not table["allow_empty"]:

        raise ValueError(
            f"{table_name}: unexpected empty dataset"
        )

    # Detect source changes during validation.
    if calculate_file_sha256(source_file) != file_checksum:

        raise RuntimeError(
            f"{table_name}: source file changed "
            "during validation"
        )

    return {
        "table_name": table_name,
        "file_name": source_file.name,
        "file_path": str(source_file.resolve()),
        "file_size_bytes": file_size,
        "file_sha256": file_checksum,
        "column_count": len(expected_columns),
        "record_count": record_count,
        "empty_file": record_count == 0,
        "existing_baseline": table["existing_baseline"],
        "status": "PASS",
    }


def validate_all_sources(config: dict) -> dict:
    """Validate all datasets configured for ingestion."""

    source_directory = (
        PROJECT_ROOT / config["source_directory"]
    )

    if not source_directory.is_dir():

        raise FileNotFoundError(
            f"Source directory not found: "
            f"{source_directory}"
        )

    configured_files = {
        table["file_name"]
        for table in config["tables"]
    }

    actual_files = {
        file.name
        for file in source_directory.glob("*.csv")
        if file.is_file()
    }

    if configured_files != actual_files:

        raise ValueError(
            "Source file inventory mismatch. "
            f"Missing: "
            f"{sorted(configured_files - actual_files)}. "
            f"Unexpected: "
            f"{sorted(actual_files - configured_files)}"
        )

    results = []

    failures = []

    print("\n--- HealthLens Source Validation ---\n")

    for table in sorted(
        config["tables"],
        key=lambda item: item["load_order"],
    ):

        source_file = (
            source_directory / table["file_name"]
        )

        try:

            result = validate_source_file(
                source_file,
                table,
            )

            results.append(result)

            print(
                f"PASS | {result['table_name']:<20} "
                f"| Columns: {result['column_count']:>2} "
                f"| Rows: {result['record_count']:>7,}"
            )

        except Exception as error:

            failures.append({
                "table_name": table["table_name"],
                "error": str(error),
            })

            print(
                f"FAIL | {table['table_name']} "
                f"| {error}"
            )

    return {
        "configured_datasets": len(config["tables"]),
        "validated_datasets": len(results),
        "failed_datasets": len(failures),
        "total_records": sum(
            result["record_count"]
            for result in results
        ),
        "empty_datasets": sum(
            result["empty_file"]
            for result in results
        ),
        "datasets": results,
        "failures": failures,
        "status": "FAIL" if failures else "PASS",
    }


def main() -> int:
    """Execute local source validation."""

    try:

        config = load_config(DEFAULT_CONFIG)

        result = validate_all_sources(config)

        print("\n--- Source Validation Summary ---\n")

        print(
            "Configured datasets:",
            result["configured_datasets"],
        )

        print(
            "Validated datasets:",
            result["validated_datasets"],
        )

        print(
            "Failed datasets:",
            result["failed_datasets"],
        )

        print(
            "Total records:",
            result["total_records"],
        )

        print(
            "Empty datasets:",
            result["empty_datasets"],
        )

        print(
            "\nSource validation:",
            result["status"],
        )

        return (
            0 if result["status"] == "PASS" else 1
        )

    except Exception:

        LOGGER.exception(
            "Source validation failed."
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(main())