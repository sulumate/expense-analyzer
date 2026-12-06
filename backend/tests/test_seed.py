from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import Transaction, User
from app.seed import DEMO_EMAIL, DEMO_PASSWORD, seed_demo_account


def test_demo_seed_is_repeatable_and_login_ready(client: TestClient) -> None:
    with SessionLocal() as db:
        seed_demo_account(db)
        seed_demo_account(db)
        users = db.scalar(select(func.count()).select_from(User))
        transactions = db.scalar(select(func.count()).select_from(Transaction))

    login = client.post("/api/v1/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    insights = client.get(
        "/api/v1/insights",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )

    assert users == 1
    assert transactions is not None and transactions > 50
    assert login.status_code == 200
    assert insights.status_code == 200
    assert insights.json()["recurring_payments"]
    anomaly_merchants = {item["merchant"] for item in insights.json()["anomalies"]}
    assert "Air Astana" in anomaly_merchants
    assert "Student residence rent" not in anomaly_merchants
