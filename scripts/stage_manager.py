"""Manage HealthLens historical files in Snowflake stages."""

import argparse
import logging
import re
from pathlib import Path

from scripts.audit_logger import calculate_file_sha256

from scripts.generate_raw_tables import (
    PROJECT_ROOT,
    DEFAULT_CONFIG,
    load_config,
    qualified_table_name,
)

from scripts.snowflake_connection import get_connection

from scripts.source_validator import validate_source_file


LOGGER = logging.getLogger(__name__)

DATASET_STAGE_PREFIX = "historical/synthea_apr2020"


def build_stage_reference(config: dict) -> str:
    """Build the fully qualified Snowflake stage reference."""

    settings = config["snowflake"]

    return "@" + qualified_table_name(
        settings["database"],
        settings["schema"],
        settings["stage"],
    )


def build_stage_directory(
    table_name: str,
    checksum: str,
) -> str:
    """Build a versioned, checksum-based stage directory."""

    if not re.fullmatch(
        r"[A-Z_][A-Z0-9_]*",
        table_name,
    ):

        raise ValueError(
            f"Invalid table name: {table_name}"
        )

    if not re.fullmatch(
        r"[a-f0-9]{64}",
        checksum,
    ):

        raise ValueError(
            "Invalid SHA-256 checksum"
        )

    return (
        f"{DATASET_STAGE_PREFIX}/"
        f"{table_name.lower()}/"
        f"{checksum}/"
    )


def build_put_sql(
    source_file: Path,
    stage_reference: str,
    stage_directory: str,
) -> str:
    """Build a Snowflake PUT command for a single CSV file."""

    local_path = source_file.resolve().as_posix()

    # Snowflake PUT uses file:// followed by an absolute path.
    if any(
        character in local_path
        for character in ("'", "*", "?", "[", "]", "\n", "\r")
    ):

        raise ValueError(
            "Unsupported character in source file path"
        )

    return (
        f"PUT 'file://{local_path}' "
        f"{stage_reference}/{stage_directory} "
        "AUTO_COMPRESS = TRUE "
        "SOURCE_COMPRESSION = NONE "
        "OVERWRITE = FALSE "
        "PARALLEL = 4"
    )


class StageManager:
    """Upload and verify historical Snowflake stage files."""

    def __init__(
        self,
        connection,
        config: dict,
    ):

        self.connection = connection

        self.stage_reference = (
            build_stage_reference(config)
        )

    def list_files(
        self,
        stage_directory: str,
    ) -> list[dict]:
        """List files under a specific stage directory."""

        with self.connection.cursor() as cursor:

            cursor.execute(
                f"LIST "
                f"{self.stage_reference}/"
                f"{stage_directory}"
            )

            return [
                {
                    "name": row[0],
                    "size_bytes": row[1],
                    "md5": row[2],
                    "last_modified": row[3],
                }
                for row in cursor.fetchall()
            ]

    def verify_staged_file(
        self,
        stage_directory: str,
        expected_file_name: str,
    ) -> dict:
        """Verify the expected staged file exists."""

        expected_path = (
            stage_directory + expected_file_name
        )

        files = self.list_files(
            stage_directory
        )

        matches = [
            file
            for file in files
            if (
                file["name"] == expected_path
                or file["name"].endswith(
                    "/" + expected_path
                )
            )
        ]

        if len(matches) != 1:

            raise RuntimeError(
                f"Expected exactly one staged file: "
                f"{expected_path}. "
                f"Found: {len(matches)}"
            )

        result = matches[0]

        if result["size_bytes"] <= 0:

            raise RuntimeError(
                f"Staged file is empty: "
                f"{expected_path}"
            )

        return result

    def upload_file(
        self,
        source_metadata: dict,
    ) -> dict:
        """Upload one validated non-empty source file."""

        if source_metadata["status"] != "PASS":

            raise ValueError(
                "Source validation must pass before upload"
            )

        if source_metadata["empty_file"]:

            raise ValueError(
                "Empty datasets must not be uploaded"
            )

        source_file = Path(
            source_metadata["file_path"]
        )

        if not source_file.is_file():

            raise FileNotFoundError(
                f"Source file not found: {source_file}"
            )

        checksum = source_metadata["file_sha256"]

        if calculate_file_sha256(source_file) != checksum:

            raise RuntimeError(
                "Source file changed after validation"
            )

        stage_directory = build_stage_directory(
            source_metadata["table_name"],
            checksum,
        )

        put_sql = build_put_sql(
            source_file,
            self.stage_reference,
            stage_directory,
        )

        with self.connection.cursor() as cursor:

            cursor.execute(put_sql)

            rows = cursor.fetchall()

            if len(rows) != 1:

                raise RuntimeError(
                    "Expected exactly one PUT result"
                )

            row = rows[0]

            put_result = {
                "source": row[0],
                "target": row[1],
                "source_size": row[2],
                "target_size": row[3],
                "source_compression": row[4],
                "target_compression": row[5],
                "status": row[6],
                "message": row[7],
            }

            put_query_id = cursor.sfqid

        if put_result["status"] not in (
            "UPLOADED",
            "SKIPPED",
        ):

            raise RuntimeError(
                f"PUT failed: {put_result['status']}. "
                f"{put_result['message']}"
            )

        if calculate_file_sha256(source_file) != checksum:

            raise RuntimeError(
                "Source file changed during upload. "
                "Do not load the staged file."
            )

        expected_file_name = (
            source_file.name + ".gz"
        )

        staged_file = self.verify_staged_file(
            stage_directory,
            expected_file_name,
        )

        return {
            "table_name": source_metadata["table_name"],
            "source_file": source_file.name,
            "source_sha256": checksum,
            "source_record_count": (
                source_metadata["record_count"]
            ),
            "stage_directory": stage_directory,
            "stage_file": (
                stage_directory + expected_file_name
            ),
            "staged_size_bytes": (
                staged_file["size_bytes"]
            ),
            "put_query_id": put_query_id,
            "upload_status": put_result["status"],
            "verification_status": "PASS",
        }


def main() -> int:
    """Run a controlled single-table upload."""

    parser = argparse.ArgumentParser(
        description=(
            "Upload a validated HealthLens CSV "
            "to the Snowflake internal stage."
        ),
    )

    parser.add_argument(
        "--table",
        required=True,
        help="Configured table name, such as ORGANIZATIONS.",
    )

    args = parser.parse_args()

    try:

        config = load_config(DEFAULT_CONFIG)

        table_name = args.table.upper()

        table = next(
            (
                item
                for item in config["tables"]
                if item["table_name"] == table_name
            ),
            None,
        )

        if table is None:

            raise ValueError(
                f"Unknown configured table: {table_name}"
            )

        if table["existing_baseline"]:

            raise ValueError(
                "Existing baseline datasets are excluded "
                "from this upload command"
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

        if metadata["empty_file"]:

            print(
                f"SKIPPED | {table_name} | "
                "Allowed empty dataset"
            )

            return 0

        print("\n--- Source File ---")

        print("Table:", table_name)

        print("File:", metadata["file_name"])

        print(
            "Records:",
            metadata["record_count"],
        )

        print(
            "SHA-256:",
            metadata["file_sha256"],
        )

        with get_connection() as connection:

            manager = StageManager(
                connection,
                config,
            )

            result = manager.upload_file(
                metadata
            )

        print("\n--- Stage Upload Summary ---\n")

        for key, value in result.items():

            print(f"{key}: {value}")

        print("\nStage upload verification: PASS")

        print("Raw table records loaded: NONE")

        return 0

    except Exception:

        LOGGER.exception(
            "Stage upload failed."
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(main())