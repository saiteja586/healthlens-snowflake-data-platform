"""Generate Snowflake raw table DDL from HealthLens metadata."""

import argparse
import json
import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_CONFIG = (
    PROJECT_ROOT / "config" / "synthea_tables.json"
)

DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "snowflake"
    / "ingestion"
    / "05_create_raw_tables.sql"
)

LINEAGE_COLUMNS = {
    "INGEST_SOURCE_FILE": "VARCHAR",
    "INGEST_FILE_ROW_NUMBER": "NUMBER(38,0)",
    "INGEST_TIMESTAMP": "TIMESTAMP_LTZ",
    "INGEST_RUN_ID": "VARCHAR(36)",
}

IDENTIFIER_PATTERN = re.compile(
    r"^[A-Z_][A-Z0-9_]{0,254}$"
)


def validate_identifier(identifier: str) -> str:
    """Validate a Snowflake SQL identifier."""

    if not isinstance(identifier, str):
        raise ValueError(
            "SQL identifier must be a string."
        )

    if not IDENTIFIER_PATTERN.fullmatch(identifier):
        raise ValueError(
            f"Invalid SQL identifier: {identifier}"
        )

    return identifier


def quote_identifier(identifier: str) -> str:
    """Safely quote a validated Snowflake identifier."""

    return f'"{validate_identifier(identifier)}"'


def load_config(config_path: Path) -> dict:
    """Read and validate the dataset metadata."""

    with config_path.open(
        encoding="utf-8"
    ) as config_file:

        config = json.load(config_file)

    validate_config(config)

    return config


def validate_config(config: dict) -> None:
    """Validate metadata required for table generation."""

    settings = config["snowflake"]

    for key in (
        "database",
        "schema",
        "warehouse",
        "stage",
        "file_format",
    ):
        validate_identifier(settings[key])

    tables = config["tables"]

    if not tables:
        raise ValueError(
            "No table configurations found."
        )

    table_names = set()
    source_files = set()
    load_orders = set()

    for table in tables:

        table_name = validate_identifier(
            table["table_name"]
        )

        if table_name in table_names:
            raise ValueError(
                f"Duplicate table name: {table_name}"
            )

        table_names.add(table_name)

        file_name = table["file_name"]

        if (
            not re.fullmatch(
                r"[a-zA-Z0-9_]+\.csv",
                file_name,
            )
        ):
            raise ValueError(
                f"Invalid source filename: {file_name}"
            )

        if file_name in source_files:
            raise ValueError(
                f"Duplicate source file: {file_name}"
            )

        source_files.add(file_name)

        load_order = table["load_order"]

        if (
            type(load_order) is not int
            or load_order < 1
        ):
            raise ValueError(
                f"Invalid load order: {load_order}"
            )

        if load_order in load_orders:
            raise ValueError(
                f"Duplicate load order: {load_order}"
            )

        load_orders.add(load_order)

        columns = table["columns"]

        if not columns:
            raise ValueError(
                f"No columns configured: {table_name}"
            )

        for column in columns:
            validate_identifier(column)

        if len(columns) != len(set(columns)):
            raise ValueError(
                f"Duplicate columns: {table_name}"
            )

        conflicts = (
            set(columns) & set(LINEAGE_COLUMNS)
        )

        if conflicts:
            raise ValueError(
                f"Reserved lineage columns in "
                f"{table_name}: {sorted(conflicts)}"
            )

        for column in table["primary_key"]:

            if column not in columns:
                raise ValueError(
                    f"Invalid primary key column: "
                    f"{table_name}.{column}"
                )


def qualified_table_name(
    database: str,
    schema: str,
    table_name: str,
) -> str:
    """Build a fully qualified Snowflake table name."""

    return ".".join(
        quote_identifier(identifier)
        for identifier in (
            database,
            schema,
            table_name,
        )
    )


def generate_create_table_sql(
    database: str,
    schema: str,
    table: dict,
) -> str:
    """Generate non-destructive raw table DDL."""

    target = qualified_table_name(
        database,
        schema,
        table["table_name"],
    )

    column_definitions = [
        f"    {quote_identifier(column)} VARCHAR"
        for column in table["columns"]
    ]

    column_definitions.extend(
        f"    {quote_identifier(column)} {data_type}"
        for column, data_type
        in LINEAGE_COLUMNS.items()
    )

    definitions = ",\n".join(column_definitions)

    return (
        f"CREATE TABLE IF NOT EXISTS {target}\n"
        f"(\n{definitions}\n)\n"
        f"COMMENT = 'HealthLens raw "
        f"{table['table_name']} records';"
    )


def generate_lineage_migration_sql(
    database: str,
    schema: str,
    table_name: str,
) -> list[str]:
    """Add lineage columns without replacing a table."""

    target = qualified_table_name(
        database,
        schema,
        table_name,
    )

    return [
        (
            f"ALTER TABLE {target}\n"
            f"ADD COLUMN IF NOT EXISTS "
            f"{quote_identifier(column)} {data_type};"
        )
        for column, data_type
        in LINEAGE_COLUMNS.items()
    ]


def generate_sql(config: dict) -> str:
    """Generate the complete raw table setup script."""

    validate_config(config)

    settings = config["snowflake"]

    database = settings["database"]
    schema = settings["schema"]

    statements = [
        "-- =====================================================",
        "-- Project: HealthLens",
        "-- Component: Metadata-Driven Raw Tables",
        "-- Generated by scripts/generate_raw_tables.py",
        "-- Source: config/synthea_tables.json",
        "-- Do not manually edit generated table definitions.",
        "-- =====================================================",
        "",
        "USE ROLE SYSADMIN;",
        f"USE DATABASE {quote_identifier(database)};",
        f"USE SCHEMA {quote_identifier(schema)};",
        "",
    ]

    for table in sorted(
        config["tables"],
        key=lambda item: item["load_order"],
    ):

        table_name = table["table_name"]

        statements.extend([
            "-- =====================================================",
            f"-- {table['load_order']}. {table_name}",
            "-- =====================================================",
            "",
            generate_create_table_sql(
                database,
                schema,
                table,
            ),
            "",
        ])

        if table["existing_baseline"]:

            statements.extend([
                "-- Preserve existing baseline records.",
                "-- Add nullable lineage columns only.",
                "",
            ])

            statements.extend(
                generate_lineage_migration_sql(
                    database,
                    schema,
                    table_name,
                )
            )

            statements.append("")

    statements.extend([
        "-- Verify raw table inventory",
        "",
        (
            f"SHOW TABLES IN SCHEMA "
            f"{quote_identifier(database)}."
            f"{quote_identifier(schema)};"
        ),
        "",
    ])

    return "\n".join(statements)


def main() -> int:
    """Generate a local SQL provisioning script."""

    parser = argparse.ArgumentParser(
        description=(
            "Generate HealthLens raw table DDL "
            "from centralized metadata."
        )
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
    )

    args = parser.parse_args()

    config = load_config(args.config)

    sql = generate_sql(config)

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    args.output.write_text(
        sql,
        encoding="utf-8",
    )

    print("\n--- HealthLens Raw Table Generation ---")
    print(f"Configured tables: {len(config['tables'])}")
    print(f"Lineage columns per table: {len(LINEAGE_COLUMNS)}")
    print(f"SQL output: {args.output}")
    print("DDL generation: PASS")
    print("Snowflake changes: NONE")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())