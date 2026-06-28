"""Unit tests for app.core.security (password hashing + JWT)."""

from datetime import timedelta

import jwt
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_password_is_not_plaintext_and_verifies():
    hashed = hash_password("password123")
    assert hashed != "password123"          # never store the plain value
    assert verify_password("password123", hashed) is True


def test_verify_password_rejects_wrong_password():
    hashed = hash_password("password123")
    assert verify_password("wrong-password", hashed) is False


def test_verify_password_handles_malformed_hash_gracefully():
    # A non-bcrypt string must return False, not raise.
    assert verify_password("anything", "not-a-real-hash") is False


def test_hash_password_allows_very_long_input():
    # > 72 bytes must not raise (bcrypt's limit is handled by truncation).
    long_password = "a" * 200
    hashed = hash_password(long_password)
    assert verify_password(long_password, hashed) is True


def test_access_token_roundtrip_preserves_claims():
    token = create_access_token(subject="user@example.com", is_admin=True)
    payload = decode_access_token(token)
    assert payload["sub"] == "user@example.com"
    assert payload["is_admin"] is True


def test_expired_token_is_rejected():
    token = create_access_token(
        subject="user@example.com", expires_delta=timedelta(minutes=-1)
    )
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_token_with_wrong_secret_is_rejected():
    token = create_access_token(subject="user@example.com")
    # A different (but adequately long) secret must fail signature verification.
    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(token, "a" * 40, algorithms=["HS256"])
