import uuid
from datetime import date
from decimal import Decimal

from app.models import Transaction, TransactionSource, TransactionType
from app.services.analytics import detect_anomalies, detect_recurring, forecast_month


def expense(
    amount: int,
    occurred_on: date,
    merchant: str = "Daily shop",
    category: str = "Groceries",
) -> Transaction:
    return Transaction(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        transaction_type=TransactionType.expense,
        amount=Decimal(amount),
        occurred_on=occurred_on,
        merchant=merchant,
        category=category,
        categorization_confidence=Decimal("1"),
        source=TransactionSource.manual,
    )


def test_robust_anomaly_detection_explains_outlier() -> None:
    transactions = [
        expense(amount, date(2026, 11, day + 1))
        for day, amount in enumerate((900, 1_000, 1_050, 1_100, 1_200, 1_300, 1_450, 65_000))
    ]

    anomalies = detect_anomalies(transactions)

    assert len(anomalies) == 1
    assert anomalies[0].amount == Decimal("65000")
    assert "times the typical expense" in anomalies[0].explanation


def test_recurring_detection_requires_stable_monthly_pattern() -> None:
    transactions = [
        expense(4_990, date(2026, month, 8), "Netflix subscription", "Subscriptions")
        for month in (8, 9, 10, 11)
    ]
    transactions.append(expense(9_000, date(2026, 11, 20), "One-off event", "Entertainment"))

    recurring = detect_recurring(transactions)

    assert len(recurring) == 1
    assert recurring[0].merchant == "Netflix subscription"
    assert recurring[0].confidence == "high"
    assert 29 <= recurring[0].interval_days <= 31


def test_forecast_reports_range_and_data_confidence() -> None:
    transactions = [
        expense(2_000, date(2026, 12, day), merchant=f"Merchant {day}") for day in range(1, 11)
    ]

    forecast = forecast_month(transactions, date(2026, 12, 1), as_of=date(2026, 12, 10))

    assert forecast.current_spend == Decimal("20000.00")
    assert forecast.projected_spend == Decimal("62000.00")
    assert forecast.confidence == "medium"
    assert forecast.lower_bound < forecast.projected_spend < forecast.upper_bound
