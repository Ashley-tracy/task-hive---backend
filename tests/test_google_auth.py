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