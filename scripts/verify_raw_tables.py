"""Verify HealthLens raw Snowflake table schemas."""

import argparse
import logging

from scripts.snowflake_connection import get_connection

from scripts.generate_raw_tables import (
    DEFAULT_CONFIG,
    LINEAGE_COLUMNS,
    load_config,
    qualified_table_name,
    quote_identifier,
)


LOGGER = logging.getLogger(__name__)

EXPECTED_USER = "HEALTHLENS_INGEST_USER"

EXPECTED_ROLE = "HEALTHLENS_INGEST_ROLE"


TYPE_MAPPING = {
    "VARCHAR": "TEXT",
    "VARCHAR(36)": "TEXT",
    "NUMBER(38,0)": "NUMBER",
    "TIMESTAMP_LTZ": "TIMESTAMP_LTZ",
}


def get_expected_columns(table: dict) -> list:
    """Build expected source and lineage columns."""

    columns = [
        (column, "VARCHAR")
        for column in table["columns"]
    ]

    columns.extend(
        LINEAGE_COLUMNS.items()
    )

    return columns


def validate_columns(
    expected_columns: list,
    actual_columns: list,
) -> list[str]:
    """Compare expected and actual column definitions."""

    errors = []

    expected_names = [
        column[0]
        for column in expected_columns
    ]

    actual_names = [
        column[0]
        for column in actual_columns
    ]

    if actual_names != expected_names:

        errors.append(
            "Column names or positions do not match. "
            f"Expected: {expected_names}. "
            f"Actual: {actual_names}."
        )

        return errors

    for expected, actual in zip(
        expected_columns,
        actual_columns,
    ):

        column_name, declared_type = expected

        actual_type = actual[1]

        if actual_type in ("VARCHAR", "STRING"):
            actual_type = "TEXT"

        expected_type = TYPE_MAPPING[declared_type]

        if actual_type != expected_type:

            errors.append(
                f"{column_name}: expected type "
                f"{expected_type}, found {actual_type}"
            )

        if actual[2] != "YES":

            errors.append(
                f"{column_name}: expected nullable column"
            )

        if declared_type == "NUMBER(38,0)":

            if (actual[3], actual[4]) != (38, 0):

                errors.append(
                    f"{column_name}: invalid precision "
                    "or scale"
                )

        if declared_type == "VARCHAR(36)":

            if actual[5] != 36:

                errors.append(
                    f"{column_name}: expected length 36"
                )

    return errors


def verify_session(cursor) -> None:
    """Ensure verification uses the service identity."""

    cursor.execute(
        """
        SELECT
            CURRENT_USER(),
            CURRENT_ROLE(),
            CURRENT_WAREHOUSE(),
            CURRENT_DATABASE(),
            CURRENT_SCHEMA()
        """
    )

    user, role, warehouse, database, schema = (
        cursor.fetchone()
    )

    print("\n--- Snowflake Session ---")

    print(f"User: {user}")
    print(f"Role: {role}")
    print(f"Warehouse: {warehouse}")
    print(f"Database: {database}")
    print(f"Schema: {schema}")

    if user != EXPECTED_USER:

        raise RuntimeError(
            f"Unexpected Snowflake user: {user}"
        )

    if role != EXPECTED_ROLE:

        raise RuntimeError(
            f"Unexpected Snowflake role: {role}"
        )

    print("Service identity verification: PASS")


def verify_tables(
    connection,
    config: dict,
    initial_state: bool = False,
) -> dict:
    """Verify configured raw table schemas and access."""

    settings = config["snowflake"]

    database = quote_identifier(
        settings["database"]
    )

    failures = []

    passed_tables = 0

    total_records = 0

    with connection.cursor() as cursor:

        verify_session(cursor)

        print("\n--- Raw Table Verification ---\n")

        for table in sorted(
            config["tables"],
            key=lambda item: item["load_order"],
        ):

            table_name = table["table_name"]

            try:

                cursor.execute(
                    f"""
                    SELECT
                        COLUMN_NAME,
                        DATA_TYPE,
                        IS_NULLABLE,
                        NUMERIC_PRECISION,
                        NUMERIC_SCALE,
                        CHARACTER_MAXIMUM_LENGTH

                    FROM {database}.INFORMATION_SCHEMA.COLUMNS

                    WHERE TABLE_SCHEMA = %s
                      AND TABLE_NAME = %s

                    ORDER BY ORDINAL_POSITION
                    """,
                    (
                        settings["schema"],
                        table_name,
                    ),
                )

                actual_columns = cursor.fetchall()

                expected_columns = (
                    get_expected_columns(table)
                )

                errors = validate_columns(
                    expected_columns,
                    actual_columns,
                )

                if errors:

                    failures.extend(
                        f"{table_name}: {error}"
                        for error in errors
                    )

                    print(f"FAIL | {table_name}")

                    continue

                target = qualified_table_name(
                    settings["database"],
                    settings["schema"],
                    table_name,
                )

                cursor.execute(
                    f"SELECT COUNT(*) FROM {target}"
                )

                actual_count = cursor.fetchone()[0]

                total_records += actual_count

                if initial_state:

                    expected_count = (
                        1171
                        if table["existing_baseline"]
                        else 0
                    )

                    if actual_count != expected_count:

                        failures.append(
                            f"{table_name}: expected "
                            f"{expected_count} records, "
                            f"found {actual_count}"
                        )

                        print(f"FAIL | {table_name}")

                        continue

                passed_tables += 1

                print(
                    f"PASS | {table_name:<20} "
                    f"| Columns: {len(actual_columns):>2} "
                    f"| Rows: {actual_count}"
                )

            except Exception as error:

                failures.append(
                    f"{table_name}: {error}"
                )

                print(f"FAIL | {table_name}")

    return {
        "configured_tables": len(config["tables"]),
        "passed_tables": passed_tables,
        "failed_tables": (
            len(config["tables"]) - passed_tables
        ),
        "total_records": total_records,
        "failures": failures,
        "status": "FAIL" if failures else "PASS",
    }


def main() -> int:
    """Execute raw table verification."""

    parser = argparse.ArgumentParser(
        description="Verify HealthLens raw Snowflake tables."
    )

    parser.add_argument(
        "--initial-state",
        action="store_true",
        help=(
            "Verify the initial patient baseline and "
            "empty state of the remaining raw tables."
        ),
    )

    args = parser.parse_args()

    try:

        config = load_config(DEFAULT_CONFIG)

        with get_connection() as connection:

            result = verify_tables(
                connection,
                config,
                initial_state=args.initial_state,
            )

        print("\n--- Verification Summary ---\n")

        print(
            "Configured tables:",
            result["configured_tables"],
        )

        print(
            "Passed tables:",
            result["passed_tables"],
        )

        print(
            "Failed tables:",
            result["failed_tables"],
        )

        print(
            "Total records:",
            result["total_records"],
        )

        if result["failures"]:

            print("\nValidation failures:")

            for failure in result["failures"]:

                print("-", failure)

        print(
            "\nRaw table verification:",
            result["status"],
        )

        return (
            0 if result["status"] == "PASS" else 1
        )

    except Exception:

        LOGGER.exception(
            "Raw table verification failed."
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(main())