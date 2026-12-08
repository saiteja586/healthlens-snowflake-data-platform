"""Source data profiling utility for the HealthLens platform."""

import argparse
import json
import logging
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

LOGGER = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_SOURCE = PROJECT_ROOT / "data" / "raw" / "synthea"

DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "generated"
    / "source_profile.json"
)

PRIMARY_KEY_TABLES = (
    "patients",
    "encounters",
    "providers",
    "organizations",
    "payers",
)

FOREIGN_KEY_RELATIONSHIPS = (
    ("encounters", "PATIENT", "patients"),
    ("encounters", "PROVIDER", "providers"),
    ("encounters", "ORGANIZATION", "organizations"),
    ("encounters", "PAYER", "payers"),
    ("providers", "ORGANIZATION", "organizations"),
    ("conditions", "PATIENT", "patients"),
    ("conditions", "ENCOUNTER", "encounters"),
    ("procedures", "PATIENT", "patients"),
    ("procedures", "ENCOUNTER", "encounters"),
    ("medications", "PATIENT", "patients"),
    ("medications", "ENCOUNTER", "encounters"),
    ("medications", "PAYER", "payers"),
    ("observations", "PATIENT", "patients"),
    ("observations", "ENCOUNTER", "encounters"),
)

ALLOWED_MISSING_ENCOUNTER_TYPES = {
    "QOLS",
    "DALY",
    "QALY",
}


def discover_csv_files(source_path: Path) -> list[Path]:
    """Discover CSV files recursively."""

    if not source_path.is_dir():
        raise FileNotFoundError(
            f"Source directory not found: {source_path}"
        )

    files = sorted(source_path.rglob("*.csv"))

    if not files:
        raise FileNotFoundError(
            f"No CSV files found in: {source_path}"
        )

    return files


def missing_mask(series: pd.Series) -> pd.Series:
    """Identify null, empty and whitespace-only values."""

    return (
        series.isna()
        | series.fillna("").str.strip().eq("")
    )


def load_csv(file_path: Path) -> pd.DataFrame:
    """Read source values without inferring numeric types."""

    return pd.read_csv(
        file_path,
        dtype="string",
        keep_default_na=False,
        encoding="utf-8-sig",
    )


def profile_dataframe(
    file_path: Path,
    dataframe: pd.DataFrame
) -> dict:
    """Generate file-level profiling statistics."""

    return {
        "file_name": file_path.name,
        "record_count": int(len(dataframe)),
        "column_count": int(len(dataframe.columns)),
        "file_size_bytes": file_path.stat().st_size,
        "columns": dataframe.columns.tolist(),
        "missing_values": {
            column: int(
                missing_mask(dataframe[column]).sum()
            )
            for column in dataframe.columns
        },
        "empty_file": bool(dataframe.empty),
    }


def validate_primary_key(
    dataframe: pd.DataFrame,
    key: str = "Id"
) -> dict:
    """Validate primary key completeness and uniqueness."""

    missing = missing_mask(dataframe[key])

    valid_keys = dataframe.loc[~missing, key]

    unique_keys = int(valid_keys.nunique())

    duplicate_keys = int(
        len(valid_keys) - unique_keys
    )

    missing_keys = int(missing.sum())

    return {
        "total_records": int(len(dataframe)),
        "unique_keys": unique_keys,
        "duplicate_keys": duplicate_keys,
        "missing_keys": missing_keys,
        "status": (
            "PASS"
            if duplicate_keys == 0 and missing_keys == 0
            else "FAIL"
        ),
    }


def validate_foreign_key(
    child: pd.DataFrame,
    parent: pd.DataFrame,
    foreign_key: str,
    allow_observation_exceptions: bool = False,
) -> dict:
    """Validate child-to-parent relationships."""

    missing = missing_mask(child[foreign_key])

    parent_ids = set(
        parent.loc[
            ~missing_mask(parent["Id"]),
            "Id"
        ]
    )

    orphans = (
        ~missing
        & ~child[foreign_key].isin(parent_ids)
    )

    expected_missing = 0

    if allow_observation_exceptions:
        expected_missing = int(
            (
                missing
                & child["DESCRIPTION"].isin(
                    ALLOWED_MISSING_ENCOUNTER_TYPES
                )
            ).sum()
        )

    missing_count = int(missing.sum())

    unexpected_missing = (
        missing_count - expected_missing
    )

    orphan_count = int(orphans.sum())

    return {
        "total_records": int(len(child)),
        "missing_keys": missing_count,
        "expected_missing_keys": expected_missing,
        "unexpected_missing_keys": unexpected_missing,
        "orphan_keys": orphan_count,
        "status": (
            "PASS"
            if unexpected_missing == 0
            and orphan_count == 0
            else "FAIL"
        ),
    }


def generate_report(source_path: Path) -> dict:
    """Generate a complete source data profiling report."""

    files = discover_csv_files(source_path)

    profiles = []
    tables = {}

    for file_path in files:

        LOGGER.info("Profiling %s", file_path.name)

        table_name = file_path.stem.lower()

        if table_name in tables:
            raise ValueError(
                f"Duplicate source table: {table_name}"
            )

        dataframe = load_csv(file_path)

        tables[table_name] = dataframe

        profiles.append(
            profile_dataframe(file_path, dataframe)
        )

    primary_keys = []

    for table in PRIMARY_KEY_TABLES:

        result = validate_primary_key(tables[table])

        primary_keys.append({
            "table": table,
            **result,
        })

    foreign_keys = []

    for child, foreign_key, parent in (
        FOREIGN_KEY_RELATIONSHIPS
    ):

        result = validate_foreign_key(
            tables[child],
            tables[parent],
            foreign_key,
            allow_observation_exceptions=(
                child == "observations"
                and foreign_key == "ENCOUNTER"
            ),
        )

        foreign_keys.append({
            "child_table": child,
            "foreign_key": foreign_key,
            "parent_table": parent,
            **result,
        })

    validations = primary_keys + foreign_keys

    failed_checks = sum(
        check["status"] == "FAIL"
        for check in validations
    )

    return {
        "project": "HealthLens",
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "summary": {
            "total_files": len(profiles),
            "total_records": sum(
                profile["record_count"]
                for profile in profiles
            ),
            "empty_files": sum(
                profile["empty_file"]
                for profile in profiles
            ),
            "total_validation_checks": len(validations),
            "failed_validation_checks": failed_checks,
            "status": (
                "PASS" if failed_checks == 0
                else "FAIL"
            ),
        },
        "file_profiles": profiles,
        "primary_key_validation": primary_keys,
        "foreign_key_validation": foreign_keys,
    }


def save_report(report: dict, output_path: Path) -> None:
    """Write the profiling results to a JSON file."""

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with output_path.open(
        "w",
        encoding="utf-8"
    ) as output_file:

        json.dump(
            report,
            output_file,
            indent=4
        )


def main() -> int:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(
        description="HealthLens source data profiler"
    )

    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help="Directory containing source CSV files",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output JSON report path",
    )

    args = parser.parse_args()

    try:
        report = generate_report(args.source)

        save_report(report, args.output)

    except (
        OSError,
        ValueError,
        KeyError,
        pd.errors.ParserError,
    ) as error:

        LOGGER.error("Profiling failed: %s", error)

        return 1

    LOGGER.info(
        "Report generated: %s",
        args.output
    )

    print(
        json.dumps(
            report["summary"],
            indent=4
        )
    )

    return (
        0 if report["summary"]["status"] == "PASS"
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())