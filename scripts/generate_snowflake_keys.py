"""Generate encrypted RSA credentials for HealthLens."""

import os
from getpass import getpass
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


KEY_SIZE = 2048

KEY_DIRECTORY = (
    Path(os.environ["LOCALAPPDATA"])
    / "HealthLens"
    / "credentials"
)

PRIVATE_KEY_PATH = (
    KEY_DIRECTORY / "healthlens_ingest_key.p8"
)

PUBLIC_KEY_PATH = (
    KEY_DIRECTORY / "healthlens_ingest_key.pub"
)


def main() -> None:
    """Generate and securely store an RSA key pair."""

    KEY_DIRECTORY.mkdir(parents=True, exist_ok=True)

    if PRIVATE_KEY_PATH.exists() or PUBLIC_KEY_PATH.exists():
        raise FileExistsError(
            "Existing key files detected. "
            "Key generation stopped to prevent overwriting."
        )

    passphrase = getpass(
        "Enter a strong private key passphrase: "
    )

    confirmation = getpass(
        "Confirm private key passphrase: "
    )

    if passphrase != confirmation:
        raise ValueError("Passphrases do not match.")

    if len(passphrase) < 16:
        raise ValueError(
            "Passphrase must contain at least 16 characters."
        )

    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=KEY_SIZE,
    )

    encrypted_private_key = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=(
            serialization.BestAvailableEncryption(
                passphrase.encode("utf-8")
            )
        ),
    )

    public_key = private_key.public_key()

    public_key_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=(
            serialization.PublicFormat.SubjectPublicKeyInfo
        ),
    )

    with PRIVATE_KEY_PATH.open("xb") as private_file:
        private_file.write(encrypted_private_key)

    with PUBLIC_KEY_PATH.open("xb") as public_file:
        public_file.write(public_key_bytes)

    print("RSA key pair generated successfully.")
    print(f"Key size: {KEY_SIZE} bits")
    print(f"Private key: {PRIVATE_KEY_PATH}")
    print(f"Public key: {PUBLIC_KEY_PATH}")
    print("Private key encryption: enabled")


if __name__ == "__main__":
    main()