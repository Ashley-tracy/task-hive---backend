def test_users_me_returns_current_user(client, make_user):
    token = make_user(name="Me User", email="me@example.com", password="secret123")
    response = client.get(
        "/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Me User"
    assert data["email"] == "me@example.com"
    assert data["avatar_url"] is None


def test_users_me_requires_token(client):
    response = client.get("/users/me")
    assert response.status_code == 401
