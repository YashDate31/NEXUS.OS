"""Symmetric encryption helpers for storing user AI provider API keys at rest."""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from nexus_api.core.config import get_settings
from nexus_api.core.exceptions import NexusError


def _get_fernet() -> Fernet:
    raw_key = get_settings().nexus_encryption_key.encode("utf-8")
    try:
        return Fernet(raw_key)
    except Exception:
        derived = base64.urlsafe_b64encode(hashlib.sha256(raw_key).digest())
        return Fernet(derived)


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a sensitive string using Fernet."""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt a Fernet-encrypted secret string."""
    try:
        return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise NexusError(
            message="Stored secret could not be decrypted.",
            code="DECRYPTION_FAILED",
            status_code=500,
        ) from exc


def mask_secret(plaintext: str) -> str:
    """Return a safe masked preview of an API key for UI display."""
    if len(plaintext) <= 8:
        return "••••••••"
    return f"{plaintext[:4]}••••••{plaintext[-4:]}"
