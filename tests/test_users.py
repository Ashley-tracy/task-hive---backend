def test_me_returns_profile(client, make_user):
    token = make_user(name="Jane Doe", email="jane@example.com")
    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Jane Doe"
    assert body["email"] == "jane@example.com"
    assert body["avatar_url"] is None
    assert "password_hash" not in body


def test_me_requires_token(client):
    response = client.get("/users/me")
    assert response.status_code in (401, 403)


def test_me_rejects_invalid_token(client):
    response = client.get("/users/me", headers={"Authorization": "Bearer not-a-token"})
    assert response.status_code == 401
