import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt
from starlette.requests import Request

from app.core.config import Settings, settings
from app.core.dependencies import get_current_user


def _request() -> Request:
    return Request({
        "type": "http",
        "method": "GET",
        "path": "/protected",
        "headers": [],
        "query_string": b"",
        "path_params": {},
    })


def _token(**overrides: object) -> str:
    claims = {
        "sub": "90d4d7a2-87f7-4a14-9e45-74d35b1b2b61",
        "aud": "authenticated",
        "iss": f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1",
        "role": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    claims.update(overrides)
    return jwt.encode(claims, settings.SUPABASE_JWT_SECRET, algorithm="HS256")


def test_development_mode_is_disabled_by_default():
    config = Settings(
        COHERE_API_KEY="test",
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_KEY="test",
        SUPABASE_JWT_SECRET="test",
        _env_file=None,
    )

    assert config.DEVELOPMENT_MODE is False


def test_missing_token_is_rejected_when_development_mode_is_disabled(monkeypatch):
    monkeypatch.setattr(settings, "DEVELOPMENT_MODE", False)

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(get_current_user(_request(), None))

    assert exc_info.value.status_code == 401


def test_invalid_token_is_rejected_even_in_development_mode(monkeypatch):
    monkeypatch.setattr(settings, "DEVELOPMENT_MODE", True)
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid")

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(get_current_user(_request(), credentials))

    assert exc_info.value.status_code == 401


def test_valid_supabase_token_authenticates_user(monkeypatch):
    monkeypatch.setattr(settings, "DEVELOPMENT_MODE", False)
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=_token())

    user = asyncio.run(get_current_user(_request(), credentials))

    assert user.id == "90d4d7a2-87f7-4a14-9e45-74d35b1b2b61"
    assert user.is_mock is False


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": "anon"},
        {"iss": "https://attacker.example/auth/v1"},
        {"role": "service_role"},
        {"exp": datetime.now(timezone.utc) - timedelta(minutes=5)},
    ],
)
def test_supabase_token_requires_expected_audience_and_issuer(monkeypatch, claims):
    monkeypatch.setattr(settings, "DEVELOPMENT_MODE", False)
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=_token(**claims))

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(get_current_user(_request(), credentials))

    assert exc_info.value.status_code == 401
