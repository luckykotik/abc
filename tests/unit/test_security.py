import pytest
from app.core.security import hash_password, verify_password


def test_password_hash_and_verify():
    encoded = hash_password("strong-pass-123")
    assert encoded != "strong-pass-123"
    assert verify_password("strong-pass-123", encoded)
    assert not verify_password("wrong-pass", encoded)


def test_short_password_rejected():
    with pytest.raises(ValueError):
        hash_password("short")
