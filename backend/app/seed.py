import random
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Budget, Transaction, TransactionSource, TransactionType, User
from app.services.categorization import categorize

DEMO_EMAIL = "demo@tengewise.app"
DEMO_PASSWORD = "demo1234"


def shift_month(value: date, months: int) -> date:
    month_index = value.year * 12 + value.month - 1 + months
    return date(month_index // 12, month_index % 12 + 1, 1)


def seed_demo_account(db: Session) -> None:
    if db.scalar(select(User).where(User.email == DEMO_EMAIL)) is not None:
        return

    user = User(
        email=DEMO_EMAIL,
        full_name="Aruzhan Student",
        password_hash=hash_password(DEMO_PASSWORD),
    )
    db.add(user)
    db.flush()

    today = date.today()
    current_month = today.replace(day=1)
    for category, limit in {
        "Groceries": 80_000,
        "Transport": 35_000,
        "Dining": 45_000,
        "Shopping": 60_000,
        "Entertainment": 30_000,
    }.items():
        db.add(
            Budget(
                user_id=user.id,
                category=category,
                month=current_month,
                limit_amount=Decimal(limit),
            )
        )

    merchants = (
        ("Magnum supermarket", 3_500, 18_000),
        ("Small groceries", 1_500, 9_000),
        ("Yandex Go taxi", 900, 4_500),
        ("ONAY bus", 100, 250),
        ("Campus canteen lunch", 1_600, 3_800),
        ("Coffee Boom", 1_200, 3_200),
        ("Аптека 24/7", 1_500, 9_000),
        ("Kino.kz tickets", 2_500, 6_500),
        ("Wildberries", 4_000, 22_000),
    )
    rng = random.Random(2529)

    for offset in range(-4, 1):
        month = shift_month(current_month, offset)
        fixed = (
            (1, "Part-time salary", 210_000, TransactionType.income, "Income"),
            (3, "Student residence rent", 62_000, TransactionType.expense, "Housing"),
            (8, "Netflix subscription", 4_990, TransactionType.expense, "Subscriptions"),
            (15, "Spotify subscription", 1_990, TransactionType.expense, "Subscriptions"),
        )
        for day, merchant, amount, transaction_type, category in fixed:
            occurred_on = month.replace(day=day)
            if occurred_on > today:
                continue
            db.add(
                Transaction(
                    user_id=user.id,
                    transaction_type=transaction_type,
                    amount=Decimal(amount),
                    occurred_on=occurred_on,
                    merchant=merchant,
                    category=category,
                    categorization_confidence=Decimal("1.000"),
                    source=TransactionSource.demo,
                )
            )

    for days_ago in range(0, 122):
        occurred_on = today - timedelta(days=days_ago)
        if rng.random() > 0.58:
            continue
        for _ in range(1 + int(rng.random() > 0.78)):
            merchant, low, high = rng.choice(merchants)
            random_amount = Decimal(rng.randint(low, high))
            category, confidence = categorize(merchant)
            db.add(
                Transaction(
                    user_id=user.id,
                    transaction_type=TransactionType.expense,
                    amount=random_amount,
                    occurred_on=occurred_on,
                    merchant=merchant,
                    description="Demo transaction",
                    category=category,
                    categorization_confidence=confidence,
                    source=TransactionSource.demo,
                )
            )

    anomaly_date = today - timedelta(days=min(4, max(0, today.day - 1)))
    db.add(
        Transaction(
            user_id=user.id,
            transaction_type=TransactionType.expense,
            amount=Decimal("186000"),
            occurred_on=anomaly_date,
            merchant="Air Astana",
            description="Unexpected flight booking",
            category="Travel",
            categorization_confidence=Decimal("1.000"),
            source=TransactionSource.demo,
        )
    )
    db.commit()
