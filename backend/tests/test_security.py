import uuid

import jwt

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_verifies_only_the_original_password() -> None:
    hashed = hash_password("correct horse battery")

    assert hashed != "correct horse battery"
    assert verify_password("correct horse battery", hashed)
    assert not verify_password("wrong password", hashed)


def test_access_token_round_trip_keeps_user_and_version() -> None:
    user_id = uuid.uuid4()
    token, expires_in = create_access_token(user_id, token_version=3)

    claims = decode_access_token(token)

    assert claims is not None
    assert claims.user_id == user_id
    assert claims.token_version == 3
    assert expires_in == get_settings().ACCESS_TOKEN_EXPIRE_MINUTES * 60


def test_tampered_token_is_rejected() -> None:
    token, _ = create_access_token(uuid.uuid4(), token_version=0)

    assert decode_access_token(token + "x") is None


def test_token_signed_with_another_key_is_rejected() -> None:
    forged = jwt.encode(
        {"sub": str(uuid.uuid4()), "ver": 0, "type": "access", "iat": 0, "exp": 2**31},
        "another-secret-key-that-is-long-enough-to-sign",
        algorithm="HS256",
    )

    assert decode_access_token(forged) is None
