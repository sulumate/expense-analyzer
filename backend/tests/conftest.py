import os
from collections.abc import Generator

os.environ.setdefault("TENWISE_DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("TENWISE_JWT_SECRET", "test-secret-that-is-long-enough-for-ci")
os.environ.setdefault("TENWISE_SEED_DEMO_DATA", "false")

import pytest
from fastapi.testclient import TestClient

from app import models  # noqa: F401
from app.db import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def clean_database() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def register_user(
    client: TestClient,
    email: str = "student@example.com",
    password: str = "student-pass-123",
) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Student User", "password": password},
    )
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
