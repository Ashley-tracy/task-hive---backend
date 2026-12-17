import pytest

from app.models.user import User
from app.utils.security import decode_token


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_register_success_returns_token(client):
    response = client.post(
        "/auth/register",
        json={
            "name": "Alice",
            "email": "alice@example.com",
            "password": "secret123",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str)
    assert data["access_token"]
    assert isinstance(decode_token(data["access_token"]), int)


def test_register_duplicate_email_returns_400(client, make_user):
    make_user(email="dup@example.com")
    response = client.post(
        "/auth/register",
        json={
            "name": "Bob",
            "email": "dup@example.com",
            "password": "secret123",
        },
    )
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"].lower()


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "No Email", "password": "secret"},
        {"name": "Bad Email", "email": "not-an-email", "password": "secret"},
        {"name": "No Password", "email": "nopass@example.com"},
    ],
)
def test_register_invalid_payload_returns_422(client, payload):
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 422


def test_login_success_returns_token(client, make_user):
    make_user(email="login@example.com", password="secret123")
    response = client.post(
        "/auth/login",
        json={"email": "login@example.com", "password": "secret123"},
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_wrong_password_returns_401(client, make_user):
    make_user(email="wrongpass@example.com", password="correct")
    response = client.post(
        "/auth/login",
        json={"email": "wrongpass@example.com", "password": "incorrect"},
    )
    assert response.status_code == 401


def test_login_unknown_email_returns_401(client):
    response = client.post(
        "/auth/login",
        json={"email": "nobody@example.com", "password": "secret123"},
    )
    assert response.status_code == 401


def test_google_auth_requires_credential(client):
    response = client.post("/auth/google", json={})
    assert response.status_code == 422


def test_google_auth_rejects_invalid_token(client):
    response = client.post("/auth/google", json={"credential": "invalid"})
    assert response.status_code in (401, 503)


def test_google_auth_creates_user_and_returns_token(client, db, monkeypatch):
    from app.routers import auth

    monkeypatch.setattr(auth.settings, "google_client_id", "test-client-id")
    monkeypatch.setattr(
        auth.google_id_token,
        "verify_oauth2_token",
        lambda credential, request, client_id: {
            "email_verified": True,
            "email": " GOOGLE@example.com ",
            "sub": "google-subject",
            "name": "Google User",
            "picture": "https://example.com/avatar.png",
        },
    )

    response = client.post("/auth/google", json={"credential": "google-token"})

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert decode_token(response.json()["access_token"])
    user = db.query(User).filter_by(email="google@example.com").one()
    assert user.name == "Google User"
    assert user.auth_provider == "google"
    assert user.avatar_url == "https://example.com/avatar.png"


def test_register_token_can_access_protected_route(client):
    register = client.post(
        "/auth/register",
        json={
            "name": "Protected",
            "email": "protected@example.com",
            "password": "secret123",
        },
    )
    token = register.json()["access_token"]
    response = client.get(
        "/tasks",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json() == []
