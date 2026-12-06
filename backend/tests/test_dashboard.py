from datetime import date

from fastapi.testclient import TestClient

from tests.conftest import register_user


def add_transaction(
    client: TestClient,
    headers: dict[str, str],
    *,
    amount: str,
    transaction_type: str,
    category: str,
    merchant: str,
) -> None:
    response = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": transaction_type,
            "amount": amount,
            "occurred_on": date.today().isoformat(),
            "merchant": merchant,
            "category": category,
        },
    )
    assert response.status_code == 201, response.text


def test_budgets_and_dashboard_use_the_same_money_totals(client: TestClient) -> None:
    headers = register_user(client)
    month = date.today().replace(day=1).isoformat()
    add_transaction(
        client,
        headers,
        amount="12000",
        transaction_type="expense",
        category="Dining",
        merchant="Campus canteen",
    )
    add_transaction(
        client,
        headers,
        amount="50000",
        transaction_type="income",
        category="Income",
        merchant="Scholarship",
    )

    upserted = client.put(
        "/api/v1/budgets",
        headers=headers,
        json={"category": "Dining", "month": month, "limit_amount": "10000"},
    )
    budgets = client.get(f"/api/v1/budgets?month={month}", headers=headers)
    dashboard = client.get(f"/api/v1/dashboard/summary?month={month}", headers=headers)

    assert upserted.status_code == 200
    assert budgets.json()[0]["spent_amount"] == "12000.00"
    assert budgets.json()[0]["status"] == "over"
    assert dashboard.json()["total_expenses"] == "12000.00"
    assert dashboard.json()["total_income"] == "50000.00"
    assert dashboard.json()["net_cash_flow"] == "38000.00"
    assert dashboard.json()["category_breakdown"][0]["category"] == "Dining"


def test_budget_validation_and_owner_scoping(client: TestClient) -> None:
    owner = register_user(client, "budget-owner@example.com")
    stranger = register_user(client, "budget-stranger@example.com")
    month = date.today().replace(day=1).isoformat()
    created = client.put(
        "/api/v1/budgets",
        headers=owner,
        json={"category": "Transport", "month": month, "limit_amount": "25000"},
    )

    hidden = client.get(f"/api/v1/budgets?month={month}", headers=stranger)
    wrong_day = client.get(f"/api/v1/budgets?month={date.today().isoformat()}", headers=owner)
    deleted_by_stranger = client.delete(f"/api/v1/budgets/{created.json()['id']}", headers=stranger)

    assert hidden.json() == []
    if date.today().day == 1:
        assert wrong_day.status_code == 200
    else:
        assert wrong_day.status_code == 422
    assert deleted_by_stranger.status_code == 404
