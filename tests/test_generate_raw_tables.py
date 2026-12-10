"""Unit tests for metadata-driven raw table generation."""

from copy import deepcopy

import pytest

from scripts.generate_raw_tables import (
    DEFAULT_CONFIG,
    LINEAGE_COLUMNS,
    generate_create_table_sql,
    generate_lineage_migration_sql,
    generate_sql,
    load_config,
    quote_identifier,
    validate_config,
    validate_identifier,
)


@pytest.fixture
def config():
    """Load the actual committed project configuration."""

    return load_config(DEFAULT_CONFIG)


def test_valid_identifier():

    assert validate_identifier("PATIENTS") == "PATIENTS"


def test_invalid_identifier():

    with pytest.raises(ValueError):

        validate_identifier("PATIENTS; DROP TABLE")


def test_quote_identifier():

    assert quote_identifier("START") == '"START"'


def test_configured_dataset_count(config):

    assert len(config["tables"]) == 16


def test_lineage_column_count():

    assert len(LINEAGE_COLUMNS) == 4


def test_create_table_sql(config):

    table = config["tables"][0]

    sql = generate_create_table_sql(
        "HEALTHLENS_DB",
        "RAW",
        table,
    )

    assert "CREATE TABLE IF NOT EXISTS" in sql

    assert (
        '"HEALTHLENS_DB"."RAW"."PATIENTS"'
        in sql
    )

    assert '"ID" VARCHAR' in sql

    for column in LINEAGE_COLUMNS:

        assert f'"{column}"' in sql


def test_existing_patient_migration():

    statements = generate_lineage_migration_sql(
        "HEALTHLENS_DB",
        "RAW",
        "PATIENTS",
    )

    assert len(statements) == 4

    assert all(
        "ADD COLUMN IF NOT EXISTS" in statement
        for statement in statements
    )


def test_generate_all_tables(config):

    sql = generate_sql(config)

    assert sql.count(
        "CREATE TABLE IF NOT EXISTS"
    ) == 16


def test_only_baseline_receives_migration(config):

    sql = generate_sql(config)

    assert sql.count("ALTER TABLE") == 4


def test_duplicate_table_names(config):

    invalid_config = deepcopy(config)

    invalid_config["tables"][1]["table_name"] = (
        invalid_config["tables"][0]["table_name"]
    )

    with pytest.raises(
        ValueError,
        match="Duplicate table name",
    ):

        validate_config(invalid_config)


def test_duplicate_load_order(config):

    invalid_config = deepcopy(config)

    invalid_config["tables"][1]["load_order"] = 1

    with pytest.raises(
        ValueError,
        match="Duplicate load order",
    ):

        validate_config(invalid_config)


def test_duplicate_columns(config):

    invalid_config = deepcopy(config)

    invalid_config["tables"][0]["columns"].append(
        "ID"
    )

    with pytest.raises(
        ValueError,
        match="Duplicate columns",
    ):

        validate_config(invalid_config)


def test_reserved_lineage_column(config):

    invalid_config = deepcopy(config)

    invalid_config["tables"][0]["columns"].append(
        "INGEST_RUN_ID"
    )

    with pytest.raises(
        ValueError,
        match="Reserved lineage columns",
    ):

        validate_config(invalid_config)


def test_invalid_primary_key(config):

    invalid_config = deepcopy(config)

    invalid_config["tables"][0]["primary_key"] = [
        "UNKNOWN_COLUMN"
    ]

    with pytest.raises(
        ValueError,
        match="Invalid primary key column",
    ):

        validate_config(invalid_config)


def test_non_destructive_sql(config):

    sql = generate_sql(config).upper()

    prohibited = (
        "CREATE OR REPLACE",
        "DROP TABLE",
        "TRUNCATE TABLE",
        "DELETE FROM",
    )

    for statement in prohibited:

        assert statement not in sql


def test_deterministic_generation(config):

    assert generate_sql(config) == generate_sql(config)