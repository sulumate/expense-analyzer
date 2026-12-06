from fastapi.testclient import TestClient

from tests.conftest import register_user


def transaction_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "transaction_type": "expense",
        "amount": "1850.50",
        "currency": "kzt",
        "occurred_on": "2026-12-01",
        "merchant": "Starbucks coffee",
        "description": "study session",
    }
    payload.update(overrides)
    return payload


def test_transaction_crud_filtering_and_automatic_category(client: TestClient) -> None:
    headers = register_user(client)

    created = client.post("/api/v1/transactions", headers=headers, json=transaction_payload())
    transaction_id = created.json()["id"]
    listed = client.get("/api/v1/transactions?category=Dining&search=star", headers=headers)
    updated = client.patch(
        f"/api/v1/transactions/{transaction_id}",
        headers=headers,
        json={"merchant": "Аптека рядом"},
    )
    deleted = client.delete(f"/api/v1/transactions/{transaction_id}", headers=headers)

    assert created.status_code == 201
    assert created.json()["category"] == "Dining"
    assert created.json()["currency"] == "KZT"
    assert listed.json()["pagination"]["total_items"] == 1
    assert updated.json()["category"] == "Health"
    assert deleted.status_code == 204


def test_transactions_are_isolated_between_users(client: TestClient) -> None:
    owner_headers = register_user(client, "owner@example.com")
    stranger_headers = register_user(client, "stranger@example.com")
    created = client.post("/api/v1/transactions", headers=owner_headers, json=transaction_payload())

    hidden = client.get(f"/api/v1/transactions/{created.json()['id']}", headers=stranger_headers)
    stranger_list = client.get("/api/v1/transactions", headers=stranger_headers)

    assert hidden.status_code == 404
    assert stranger_list.json()["items"] == []


def test_csv_import_validates_rows_and_skips_duplicates(client: TestClient) -> None:
    headers = register_user(client)
    statement = (
        "date,description,amount,type\n"
        "2026-12-01,Magnum supermarket,-4500,expense\n"
        "02.12.2026,Monthly scholarship,65000,income\n"
        "not-a-date,Broken row,1500,expense\n"
    )

    first = client.post(
        "/api/v1/transactions/import",
        headers=headers,
        files={"file": ("statement.csv", statement, "text/csv")},
    )
    second = client.post(
        "/api/v1/transactions/import",
        headers=headers,
        files={"file": ("statement.csv", statement, "text/csv")},
    )
    listed = client.get("/api/v1/transactions?page_size=100", headers=headers)

    assert first.status_code == 201
    assert first.json()["imported_rows"] == 2
    assert first.json()["invalid_rows"] == 1
    assert second.json()["duplicate_rows"] == 2
    assert second.json()["invalid_rows"] == 1
    assert listed.json()["pagination"]["total_items"] == 2


def test_custom_category_rule_takes_priority(client: TestClient) -> None:
    headers = register_user(client)
    created_rule = client.post(
        "/api/v1/categories/rules",
        headers=headers,
        json={"keyword": "campus canteen", "category": "Education"},
    )
    transaction = client.post(
        "/api/v1/transactions",
        headers=headers,
        json=transaction_payload(merchant="Campus canteen"),
    )

    assert created_rule.status_code == 201
    assert transaction.json()["category"] == "Education"
    assert transaction.json()["categorization_confidence"] == "0.990"


def test_transaction_list_is_paginated(client: TestClient) -> None:
    headers = register_user(client)
    for index in range(3):
        response = client.post(
            "/api/v1/transactions",
            headers=headers,
            json=transaction_payload(merchant=f"Merchant {index}"),
        )
        assert response.status_code == 201

    first_page = client.get("/api/v1/transactions?page=1&page_size=2", headers=headers)
    second_page = client.get("/api/v1/transactions?page=2&page_size=2", headers=headers)

    assert len(first_page.json()["items"]) == 2
    assert len(second_page.json()["items"]) == 1
    assert first_page.json()["pagination"]["total_pages"] == 2
