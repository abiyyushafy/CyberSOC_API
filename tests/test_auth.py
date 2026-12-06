def register_user(client, username="testviewer"):
    return client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": "SecurePassword123!"
        }
    )


def login_user(client):
    return client.post(
        "/api/v1/auth/login",
        json={
            "email": "testviewer@example.com",
            "password": "SecurePassword123!"
        }
    )


def test_register_user_success(client):
    response = register_user(client)

    assert response.status_code == 201

    data = response.get_json()["data"]

    assert data["username"] == "testviewer"
    assert data["role"] == "viewer"
    assert "password_hash" not in data


def test_register_cannot_choose_admin_role(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "attacker",
            "email": "attacker@example.com",
            "password": "SecurePassword123!",
            "role": "admin",
            "role_id": 1
        }
    )

    assert response.status_code == 201

    data = response.get_json()["data"]

    assert data["role"] == "viewer"


def test_login_success(client):
    register_user(client)

    response = login_user(client)

    assert response.status_code == 200

    data = response.get_json()["data"]

    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "Bearer"


def test_login_invalid_password(client):
    register_user(client)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "testviewer@example.com",
            "password": "WrongPassword123!"
        }
    )

    assert response.status_code == 401


def test_me_requires_authentication(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_me_with_valid_token(client):
    register_user(client)

    login_response = login_user(client)
    access_token = login_response.get_json()["data"]["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )

    assert response.status_code == 200
    assert response.get_json()["data"]["username"] == "testviewer"


def test_refresh_token(client):
    register_user(client)

    login_response = login_user(client)
    refresh_token = login_response.get_json()["data"]["refresh_token"]

    response = client.post(
        "/api/v1/auth/refresh",
        headers={
            "Authorization": f"Bearer {refresh_token}"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.get_json()["data"]


def test_invalid_token(client):
    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401
