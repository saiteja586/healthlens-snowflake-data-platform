"""Unit tests for HealthLens Snowflake connectivity."""

from unittest.mock import MagicMock, patch

import pytest

from scripts import snowflake_connection as sf


@pytest.fixture
def connection_config(monkeypatch, tmp_path):
    """Provide isolated connection configuration."""

    private_key = tmp_path / "test_key.p8"

    private_key.write_bytes(b"mock-private-key")

    monkeypatch.setenv(
        "SNOWFLAKE_ACCOUNT",
        "TESTORG-TESTACCOUNT",
    )

    monkeypatch.setenv(
        "SNOWFLAKE_PRIVATE_KEY_PATH",
        str(private_key),
    )

    return private_key


def test_custom_private_key_path(
    monkeypatch, tmp_path
):
    """Verify the custom private key path."""

    key_path = tmp_path / "custom_key.p8"

    monkeypatch.setenv(
        "SNOWFLAKE_PRIVATE_KEY_PATH",
        str(key_path),
    )

    assert sf.get_private_key_path() == key_path


def test_default_private_key_path(
    monkeypatch, tmp_path
):
    """Verify the default Windows key location."""

    monkeypatch.delenv(
        "SNOWFLAKE_PRIVATE_KEY_PATH",
        raising=False,
    )

    monkeypatch.setenv(
        "LOCALAPPDATA",
        str(tmp_path),
    )

    expected = (
        tmp_path
        / "HealthLens"
        / "credentials"
        / "healthlens_ingest_key.p8"
    )

    assert sf.get_private_key_path() == expected


def test_missing_key_path_configuration(monkeypatch):
    """Reject missing key path configuration."""

    monkeypatch.delenv(
        "SNOWFLAKE_PRIVATE_KEY_PATH",
        raising=False,
    )

    monkeypatch.delenv(
        "LOCALAPPDATA",
        raising=False,
    )

    with pytest.raises(
        ValueError,
        match="LOCALAPPDATA",
    ):
        sf.get_private_key_path()


def test_missing_account_identifier(monkeypatch):
    """Reject a missing account identifier."""

    monkeypatch.delenv(
        "SNOWFLAKE_ACCOUNT",
        raising=False,
    )

    with pytest.raises(
        ValueError,
        match="SNOWFLAKE_ACCOUNT",
    ):
        sf.get_connection(
            passphrase="mock-passphrase"
        )


def test_missing_private_key(
    monkeypatch, tmp_path
):
    """Reject a nonexistent private key file."""

    monkeypatch.setenv(
        "SNOWFLAKE_ACCOUNT",
        "TESTORG-TESTACCOUNT",
    )

    monkeypatch.setenv(
        "SNOWFLAKE_PRIVATE_KEY_PATH",
        str(tmp_path / "missing_key.p8"),
    )

    with pytest.raises(FileNotFoundError):
        sf.get_connection(
            passphrase="mock-passphrase"
        )


def test_empty_passphrase(connection_config):
    """Reject an empty private key passphrase."""

    with pytest.raises(
        ValueError,
        match="passphrase cannot be empty",
    ):
        sf.get_connection(passphrase="")


def test_successful_connection(connection_config):
    """Verify secure connector configuration."""

    mock_connection = MagicMock()

    with patch(
        "scripts.snowflake_connection."
        "snowflake.connector.connect",
        return_value=mock_connection,
    ) as mock_connect:

        result = sf.get_connection(
            passphrase="mock-passphrase"
        )

    assert result is mock_connection

    mock_connect.assert_called_once_with(
        account="TESTORG-TESTACCOUNT",
        user="HEALTHLENS_INGEST_USER",
        authenticator="SNOWFLAKE_JWT",
        private_key_file=str(connection_config),
        private_key_file_pwd="mock-passphrase",
        role="HEALTHLENS_INGEST_ROLE",
        warehouse="HEALTHLENS_WH",
        database="HEALTHLENS_DB",
        schema="RAW",
        login_timeout=30,
        network_timeout=60,
        session_parameters={
            "QUERY_TAG": (
                "HEALTHLENS_PYTHON_INGESTION"
            ),
            "TIMEZONE": "UTC",
        },
    )


def test_prompt_for_passphrase(connection_config):
    """Verify secure interactive passphrase input."""

    with patch(
        "scripts.snowflake_connection.getpass",
        return_value="mock-passphrase",
    ) as mock_getpass:

        with patch(
            "scripts.snowflake_connection."
            "snowflake.connector.connect",
            return_value=MagicMock(),
        ):

            sf.get_connection()

    mock_getpass.assert_called_once()


def create_mock_connection(
    patient_count=1171,
    session_context=None,
):
    """Create a simulated Snowflake connection."""

    connection = MagicMock()

    connection.__enter__.return_value = connection

    cursor = MagicMock()

    connection.cursor.return_value = cursor

    cursor.__enter__.return_value = cursor

    if session_context is None:
        session_context = (
            "HEALTHLENS_INGEST_USER",
            "HEALTHLENS_INGEST_ROLE",
            "HEALTHLENS_WH",
            "HEALTHLENS_DB",
            "RAW",
            "TEST_VERSION",
        )

    cursor.fetchone.side_effect = [
        session_context,
        (patient_count,),
    ]

    return connection, cursor


def test_successful_patient_reconciliation(capsys):
    """Verify successful patient count reconciliation."""

    connection, cursor = create_mock_connection()

    with patch(
        "scripts.snowflake_connection.get_connection",
        return_value=connection,
    ):

        sf.test_connection()

    output = capsys.readouterr().out

    assert "Actual patient records: 1171" in output
    assert "Difference: 0" in output
    assert "Reconciliation status: PASS" in output
    assert cursor.execute.call_count == 2

    connection.__exit__.assert_called_once()
    cursor.__exit__.assert_called_once()


def test_patient_count_mismatch():
    """Detect source-to-target count mismatches."""

    connection, _ = create_mock_connection(
        patient_count=1170
    )

    with patch(
        "scripts.snowflake_connection.get_connection",
        return_value=connection,
    ):

        with pytest.raises(
            RuntimeError,
            match="Patient count reconciliation failed",
        ):

            sf.test_connection()

    connection.__exit__.assert_called_once()


def test_unexpected_session_context():
    """Reject unexpected session roles."""

    connection, cursor = create_mock_connection(
        session_context=(
            "HEALTHLENS_INGEST_USER",
            "SYSADMIN",
            "HEALTHLENS_WH",
            "HEALTHLENS_DB",
            "RAW",
            "TEST_VERSION",
        )
    )

    with patch(
        "scripts.snowflake_connection.get_connection",
        return_value=connection,
    ):

        with pytest.raises(
            RuntimeError,
            match="session context",
        ):

            sf.test_connection()

    assert cursor.execute.call_count == 1


def test_main_success(capsys):
    """Verify successful command-line execution."""

    with patch(
        "scripts.snowflake_connection.test_connection"
    ):

        result = sf.main()

    assert result == 0

    assert (
        "Snowflake connectivity test: PASS"
        in capsys.readouterr().out
    )


def test_main_failure():
    """Verify unsuccessful command-line execution."""

    with patch(
        "scripts.snowflake_connection.test_connection",
        side_effect=ValueError(
            "Simulated connection failure"
        ),
    ):

        result = sf.main()

    assert result == 1