"""Unit tests for HealthLens source validation."""

import hashlib

import pytest

from scripts.source_validator import (
    validate_source_file,
    validate_all_sources,
)


@pytest.fixture
def table():

    return {
        "table_name": "SAMPLE",
        "file_name": "sample.csv",
        "columns": ["ID", "NAME"],
        "load_order": 1,
        "allow_empty": False,
        "existing_baseline": False,
    }


def test_valid_source_file(tmp_path, table):

    source_file = tmp_path / "sample.csv"

    source_file.write_text(
        "ID,NAME\n1,John\n2,Sarah\n",
        encoding="utf-8",
    )

    result = validate_source_file(
        source_file,
        table,
    )

    assert result["status"] == "PASS"

    assert result["record_count"] == 2

    assert result["column_count"] == 2

    assert result["empty_file"] is False


def test_missing_source_file(tmp_path, table):

    with pytest.raises(FileNotFoundError):

        validate_source_file(
            tmp_path / "missing.csv",
            table,
        )


def test_header_mismatch(tmp_path, table):

    source_file = tmp_path / "sample.csv"

    source_file.write_text(
        "ID,WRONG_COLUMN\n1,John\n",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="CSV header mismatch",
    ):

        validate_source_file(
            source_file,
            table,
        )


def test_missing_record_field(tmp_path, table):

    source_file = tmp_path / "sample.csv"

    source_file.write_text(
        "ID,NAME\n1,John\n2\n",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="column count mismatch",
    ):

        validate_source_file(
            source_file,
            table,
        )


def test_extra_record_field(tmp_path, table):

    source_file = tmp_path / "sample.csv"

    source_file.write_text(
        "ID,NAME\n1,John,Extra\n",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="column count mismatch",
    ):

        validate_source_file(
            source_file,
            table,
        )


def test_unexpected_empty_dataset(tmp_path, table):

    source_file = tmp_path / "sample.csv"

    source_file.write_text(
        "ID,NAME\n",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="unexpected empty dataset",
    ):

        validate_source_file(
            source_file,
            table,
        )


def test_allowed_empty_dataset(tmp_path, table):

    table["allow_empty"] = True

    source_file = tmp_path / "sample.csv"

    source_file.write_text(
        "ID,NAME\n",
        encoding="utf-8",
    )

    result = validate_source_file(
        source_file,
        table,
    )

    assert result["record_count"] == 0

    assert result["empty_file"] is True

    assert result["status"] == "PASS"


def test_source_checksum(tmp_path, table):

    source_file = tmp_path / "sample.csv"

    content = b"ID,NAME\n1,John\n"

    source_file.write_bytes(content)

    result = validate_source_file(
        source_file,
        table,
    )

    expected = hashlib.sha256(content).hexdigest()

    assert result["file_sha256"] == expected

    assert result["file_size_bytes"] == len(content)


def test_quoted_csv_fields(tmp_path, table):

    source_file = tmp_path / "sample.csv"

    source_file.write_text(
        'ID,NAME\n1,"John, Smith"\n',
        encoding="utf-8",
    )

    result = validate_source_file(
        source_file,
        table,
    )

    assert result["record_count"] == 1

    assert result["status"] == "PASS"


def test_blank_lines(tmp_path, table):

    source_file = tmp_path / "sample.csv"

    source_file.write_text(
        "ID,NAME\n1,John\n\n2,Sarah\n",
        encoding="utf-8",
    )

    result = validate_source_file(
        source_file,
        table,
    )

    assert result["record_count"] == 2


def test_all_sources(tmp_path, table):

    source_file = tmp_path / "sample.csv"

    source_file.write_text(
        "ID,NAME\n1,John\n",
        encoding="utf-8",
    )

    config = {
        "source_directory": str(tmp_path),
        "tables": [table],
    }

    result = validate_all_sources(config)

    assert result["status"] == "PASS"

    assert result["validated_datasets"] == 1

    assert result["total_records"] == 1


def test_unexpected_source_file(tmp_path, table):

    (tmp_path / "sample.csv").write_text(
        "ID,NAME\n1,John\n",
        encoding="utf-8",
    )

    (tmp_path / "unexpected.csv").write_text(
        "ID\n1\n",
        encoding="utf-8",
    )

    config = {
        "source_directory": str(tmp_path),
        "tables": [table],
    }

    with pytest.raises(
        ValueError,
        match="Source file inventory mismatch",
    ):

        validate_all_sources(config)


def test_missing_header(tmp_path, table):

    source_file = tmp_path / "sample.csv"

    source_file.write_bytes(b"")

    with pytest.raises(
        ValueError,
        match="CSV header is missing",
    ):

        validate_source_file(
            source_file,
            table,
        )


def test_case_insensitive_header(tmp_path, table):

    source_file = tmp_path / "sample.csv"

    source_file.write_text(
        "Id,Name\n1,John\n",
        encoding="utf-8",
    )

    result = validate_source_file(
        source_file,
        table,
    )

    assert result["status"] == "PASS"