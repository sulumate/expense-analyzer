from fastapi.testclient import TestClient

from tests.conftest import register_user


def test_register_login_and_current_user(client: TestClient) -> None:
    headers = register_user(client)

    current_user = client.get("/api/v1/auth/me", headers=headers)
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "STUDENT@example.com", "password": "student-pass-123"},
    )

    assert current_user.status_code == 200
    assert current_user.json()["email"] == "student@example.com"
    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"


def test_auth_rejects_duplicate_email_and_bad_password(client: TestClient) -> None:
    register_user(client)

    duplicate = client.post(
        "/api/v1/auth/register",
        json={
            "email": "student@example.com",
            "full_name": "Another Student",
            "password": "another-pass-123",
        },
    )
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "student@example.com", "password": "not-the-password"},
    )

    assert duplicate.status_code == 409
    assert bad_login.status_code == 401


def test_protected_endpoint_requires_a_valid_token(client: TestClient) -> None:
    missing = client.get("/api/v1/transactions")
    invalid = client.get(
        "/api/v1/transactions", headers={"Authorization": "Bearer definitely-not-a-jwt"}
    )

    assert missing.status_code == 401
    assert invalid.status_code == 401
