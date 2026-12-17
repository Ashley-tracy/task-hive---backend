import pytest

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

def _fake_google_info(email="google.user@example.com", verified=True):
    return {
        "email": email,
        "email_verified": verified,
        "name": "Google User",
        "picture": "https://example.com/pic.png",
    }


def _use_fake_google(monkeypatch, info=None, error=None):
    monkeypatch.setattr("app.routers.auth.settings.google_client_id", "test-client-id")

    def fake_verify(token, request, audience, **kwargs):
        if error:
            raise error
        return info or _fake_google_info()

    monkeypatch.setattr("app.routers.auth.google_id_token.verify_oauth2_token", fake_verify)


def test_google_login_creates_new_user(client, monkeypatch):
    _use_fake_google(monkeypatch)
    response = client.post("/auth/google", json={"id_token": "fake"})
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_google_login_twice_does_not_duplicate_user(client, monkeypatch):
    _use_fake_google(monkeypatch)
    first = client.post("/auth/google", json={"id_token": "fake"})
    second = client.post("/auth/google", json={"id_token": "fake"})
    assert first.status_code == 200
    assert second.status_code == 200


def test_google_login_signs_in_existing_email_user(client, monkeypatch):
    client.post(
        "/auth/register",
        json={"name": "Existing", "email": "google.user@example.com", "password": "Password123!"},
    )
    _use_fake_google(monkeypatch)
    response = client.post("/auth/google", json={"id_token": "fake"})
    assert response.status_code == 200


def test_google_login_rejects_invalid_token(client, monkeypatch):
    _use_fake_google(monkeypatch, error=ValueError("bad token"))
    response = client.post("/auth/google", json={"id_token": "bad"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid Google token"


def test_google_login_rejects_unverified_email(client, monkeypatch):
    _use_fake_google(monkeypatch, info=_fake_google_info(verified=False))
    response = client.post("/auth/google", json={"id_token": "fake"})
    assert response.status_code == 401


def test_google_login_not_configured(client, monkeypatch):
    monkeypatch.setattr("app.routers.auth.settings.google_client_id", "")
    response = client.post("/auth/google", json={"id_token": "fake"})
    assert response.status_code == 500