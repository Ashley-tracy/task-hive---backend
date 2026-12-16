import jwt
import pytest
from fastapi import HTTPException

from app.config import settings
from app.utils.security import decode_token


def test_decode_token_returns_user_id():
    token = jwt.encode({"sub": "42"}, settings.secret_key, algorithm=settings.algorithm)
    assert decode_token(token) == 42


def test_decode_token_invalid_raises_401():
    with pytest.raises(HTTPException) as exc:
        decode_token("not-a-real-token")
    assert exc.value.status_code == 401