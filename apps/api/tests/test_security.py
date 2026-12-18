"""Unit tests for Argon2id hashing, JWT lifecycle, and Fernet secret encryption."""

from uuid import uuid4

import pytest

from nexus_api.core.encryption import decrypt_secret, encrypt_secret, mask_secret
from nexus_api.core.exceptions import NexusError
from nexus_api.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)


def test_argon2_password_roundtrip() -> None:
    hashed = hash_password("Cyberpunk2077!")
    assert hashed != "Cyberpunk2077!"
    assert verify_password("Cyberpunk2077!", hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_jwt_access_token_roundtrip_and_invalid() -> None:
    uid = uuid4()
    sid = uuid4()
    token, ttl = create_access_token(uid, sid)
    assert ttl > 0
    payload = decode_access_token(token)
    assert payload["sub"] == str(uid)
    assert payload["sid"] == str(sid)

    with pytest.raises(NexusError) as exc_info:
        decode_access_token("not.a.jwt")
    assert exc_info.value.status_code == 401


def test_refresh_token_hashing_is_deterministic() -> None:
    raw = generate_refresh_token()
    assert len(raw) >= 40
    assert hash_refresh_token(raw) == hash_refresh_token(raw)
    assert hash_refresh_token(raw) != raw


def test_fernet_secret_encryption_and_masking() -> None:
    secret = "sk-nexus-test-key-1234567890"
    encrypted = encrypt_secret(secret)
    assert encrypted != secret
    assert decrypt_secret(encrypted) == secret
    assert mask_secret(secret) == "sk-n••••••7890"
    assert mask_secret("short") == "••••••••"
