"""Secure Snowflake connectivity for the HealthLens platform."""

import logging
import os
from getpass import getpass
from pathlib import Path

import snowflake.connector
from snowflake.connector import SnowflakeConnection
from snowflake.connector.errors import Error


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

LOGGER = logging.getLogger(__name__)


# HealthLens Snowflake configuration

SNOWFLAKE_USER = "HEALTHLENS_INGEST_USER"
SNOWFLAKE_ROLE = "HEALTHLENS_INGEST_ROLE"
SNOWFLAKE_WAREHOUSE = "HEALTHLENS_WH"
SNOWFLAKE_DATABASE = "HEALTHLENS_DB"
SNOWFLAKE_SCHEMA = "RAW"


def get_private_key_path() -> Path:
    """Locate the encrypted private key."""

    custom_path = os.environ.get(
        "SNOWFLAKE_PRIVATE_KEY_PATH"
    )

    if custom_path:
        return Path(custom_path).expanduser()

    local_app_data = os.environ.get("LOCALAPPDATA")

    if not local_app_data:
        raise ValueError(
            "LOCALAPPDATA is not configured. "
            "Set SNOWFLAKE_PRIVATE_KEY_PATH instead."
        )

    return (
        Path(local_app_data)
        / "HealthLens"
        / "credentials"
        / "healthlens_ingest_key.p8"
    )


def get_connection(
    passphrase: str | None = None,
) -> SnowflakeConnection:
    """Establish a secure Snowflake connection."""

    account = os.environ.get(
        "SNOWFLAKE_ACCOUNT", ""
    ).strip()

    if not account:
        raise ValueError(
            "SNOWFLAKE_ACCOUNT environment variable "
            "is not configured."
        )

    private_key_path = get_private_key_path()

    if not private_key_path.is_file():
        raise FileNotFoundError(
            f"Private key not found: {private_key_path}"
        )

    if passphrase is None:
        passphrase = getpass(
            "Enter your private key passphrase: "
        )

    if not passphrase:
        raise ValueError(
            "Private key passphrase cannot be empty."
        )

    LOGGER.info(
        "Connecting to Snowflake using key-pair authentication."
    )

    connection = snowflake.connector.connect(
        account=account,
        user=SNOWFLAKE_USER,
        authenticator="SNOWFLAKE_JWT",
        private_key_file=str(private_key_path),
        private_key_file_pwd=passphrase,
        role=SNOWFLAKE_ROLE,
        warehouse=SNOWFLAKE_WAREHOUSE,
        database=SNOWFLAKE_DATABASE,
        schema=SNOWFLAKE_SCHEMA,
        login_timeout=30,
        network_timeout=60,
        session_parameters={
            "QUERY_TAG": "HEALTHLENS_PYTHON_INGESTION",
            "TIMEZONE": "UTC",
        },
    )

    LOGGER.info(
        "Snowflake connection established successfully."
    )

    return connection


def test_connection() -> None:
    """Verify session context and raw patient access."""

    with get_connection() as connection:

        with connection.cursor() as cursor:

            LOGGER.info("Verifying session context.")

            cursor.execute(
                """
                SELECT
                    CURRENT_USER(),
                    CURRENT_ROLE(),
                    CURRENT_WAREHOUSE(),
                    CURRENT_DATABASE(),
                    CURRENT_SCHEMA(),
                    CURRENT_VERSION()
                """
            )

            result = cursor.fetchone()

            if result is None:
                raise RuntimeError(
                    "Session verification returned no result."
                )

            labels = (
                "User",
                "Role",
                "Warehouse",
                "Database",
                "Schema",
                "Snowflake version",
            )

            print("\n--- Snowflake Session Context ---")

            for label, value in zip(labels, result):
                print(f"{label}: {value}")

            expected_context = (
                SNOWFLAKE_USER,
                SNOWFLAKE_ROLE,
                SNOWFLAKE_WAREHOUSE,
                SNOWFLAKE_DATABASE,
                SNOWFLAKE_SCHEMA,
            )

            if tuple(result[:5]) != expected_context:
                raise RuntimeError(
                    "Snowflake session context does not "
                    "match the expected configuration."
                )

            LOGGER.info(
                "Snowflake session context verified."
            )

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM HEALTHLENS_DB.RAW.PATIENTS
                """
            )

            count_result = cursor.fetchone()

            if count_result is None:
                raise RuntimeError(
                    "Patient count query returned no result."
                )

            patient_count = int(count_result[0])

            print("\n--- Patient Table Verification ---")
            print(f"Expected patient records: 1171")
            print(f"Actual patient records: {patient_count}")
            print(f"Difference: {patient_count - 1171}")

            if patient_count != 1171:
                raise RuntimeError(
                    "Patient count reconciliation failed."
                )

            print("Reconciliation status: PASS")

    LOGGER.info(
        "Snowflake connection closed successfully."
    )


def main() -> int:
    """Command-line entry point."""

    try:
        test_connection()

    except (
        Error,
        OSError,
        ValueError,
        RuntimeError,
    ) as error:

        LOGGER.error(
            "Snowflake connectivity test failed: %s",
            error,
        )

        return 1

    print("\nSnowflake connectivity test: PASS")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())