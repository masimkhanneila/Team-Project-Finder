from datetime import datetime, timedelta, timezone

import jwt
from app.config import JWT_SECRET_KEY
from tests.conftest import signup, login


def auth_headers(payload):
    token = jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm="HS256"
    )
    return {"Authorization": f"Bearer {token}"}


def test_expired_token(client):
    headers = auth_headers({
        "sub": "1",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=5)
    })

    assert client.get(
        "/api/auth/me", headers=headers
    ).status_code == 401


def test_token_without_expiration(client):
    user = signup(client, "Student One", "student@example.com")

    headers = auth_headers({"sub": str(user["id"])})

    assert client.get(
        "/api/auth/me", headers=headers
    ).status_code == 401


def test_token_without_subject(client):
    headers = auth_headers({
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5)
    })

    assert client.get(
        "/api/auth/me", headers=headers
    ).status_code == 401


def test_token_for_nonexistent_user(client):
    headers = auth_headers({
        "sub": "999999",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5)
    })

    assert client.get(
        "/api/auth/me", headers=headers
    ).status_code == 401


def test_valid_token_still_works(client):
    signup(client, "Student One", "student@example.com")
    headers = login(client, "student@example.com")

    assert client.get(
        "/api/auth/me", headers=headers
    ).status_code == 200


def test_unknown_email_uses_dummy_hash(client, monkeypatch):
    from app.services import auth_service

    calls = []

    def fake_verify(password, hashed):
        calls.append(hashed)
        return False

    monkeypatch.setattr(
        auth_service, "verify_password", fake_verify
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert calls == [auth_service.DUMMY_HASH]