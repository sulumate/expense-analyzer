import calendar
import itertools
import statistics
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.models import Transaction, TransactionType
from app.services.categorization import normalize_text

MONEY = Decimal("0.01")


def round_money(value: Decimal) -> Decimal:
    return value.quantize(MONEY, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class AnomalyResult:
    transaction_id: uuid.UUID
    merchant: str
    category: str
    occurred_on: date
    amount: Decimal
    score: Decimal
    explanation: str


@dataclass(frozen=True)
class RecurringResult:
    merchant: str
    category: str
    typical_amount: Decimal
    occurrences: int
    interval_days: int
    next_expected_on: date
    confidence: str


@dataclass(frozen=True)
class ForecastResult:
    current_spend: Decimal
    projected_spend: Decimal
    lower_bound: Decimal
    upper_bound: Decimal
    days_elapsed: int
    days_in_month: int
    confidence: str
    explanation: str


def detect_anomalies(transactions: list[Transaction]) -> list[AnomalyResult]:
    expenses = [item for item in transactions if item.transaction_type == TransactionType.expense]
    if len(expenses) < 8:
        return []

    amounts = [item.amount for item in expenses]
    median_amount = Decimal(statistics.median(amounts))
    deviations = [abs(amount - median_amount) for amount in amounts]
    mad = Decimal(statistics.median(deviations))
    if mad == 0:
        return []

    results: list[AnomalyResult] = []
    for transaction in expenses:
        score = Decimal("0.6745") * abs(transaction.amount - median_amount) / mad
        if score <= Decimal("3.5") or transaction.amount <= median_amount:
            continue
        multiple = transaction.amount / median_amount if median_amount else Decimal(0)
        results.append(
            AnomalyResult(
                transaction_id=transaction.id,
                merchant=transaction.merchant,
                category=transaction.category,
                occurred_on=transaction.occurred_on,
                amount=transaction.amount,
                score=score.quantize(Decimal("0.1")),
                explanation=(
                    f"This payment is {multiple.quantize(Decimal('0.1'))} times the typical "
                    "expense in the selected history."
                ),
            )
        )
    return sorted(results, key=lambda item: item.score, reverse=True)[:8]


def detect_recurring(transactions: list[Transaction]) -> list[RecurringResult]:
    grouped: dict[str, list[Transaction]] = defaultdict(list)
    for transaction in transactions:
        if transaction.transaction_type == TransactionType.expense:
            grouped[normalize_text(transaction.merchant)].append(transaction)

    results: list[RecurringResult] = []
    for entries in grouped.values():
        ordered = sorted(entries, key=lambda item: item.occurred_on)
        if len(ordered) < 3:
            continue
        intervals = [
            (current.occurred_on - previous.occurred_on).days
            for previous, current in itertools.pairwise(ordered)
        ]
        interval = round(statistics.median(intervals))
        if not 24 <= interval <= 38:
            continue
        typical_amount = Decimal(statistics.median([entry.amount for entry in ordered]))
        if typical_amount == 0:
            continue
        max_variation = max(
            abs(entry.amount - typical_amount) / typical_amount for entry in ordered
        )
        if max_variation > Decimal("0.20"):
            continue

        results.append(
            RecurringResult(
                merchant=ordered[-1].merchant,
                category=ordered[-1].category,
                typical_amount=round_money(typical_amount),
                occurrences=len(ordered),
                interval_days=interval,
                next_expected_on=ordered[-1].occurred_on + timedelta(days=interval),
                confidence="high" if len(ordered) >= 4 else "medium",
            )
        )
    return sorted(results, key=lambda item: item.typical_amount, reverse=True)


def forecast_month(
    transactions: list[Transaction], month: date, *, as_of: date | None = None
) -> ForecastResult:
    today = as_of or date.today()
    days_in_month = calendar.monthrange(month.year, month.month)[1]
    if (month.year, month.month) == (today.year, today.month):
        days_elapsed = today.day
    else:
        days_elapsed = days_in_month

    current_spend = sum(
        (
            item.amount
            for item in transactions
            if item.transaction_type == TransactionType.expense
            and item.occurred_on.year == month.year
            and item.occurred_on.month == month.month
            and item.occurred_on.day <= days_elapsed
        ),
        start=Decimal(0),
    )
    if current_spend == 0 or days_elapsed == 0:
        return ForecastResult(
            current_spend=Decimal(0),
            projected_spend=Decimal(0),
            lower_bound=Decimal(0),
            upper_bound=Decimal(0),
            days_elapsed=days_elapsed,
            days_in_month=days_in_month,
            confidence="low",
            explanation="Add a few expenses to calculate a monthly projection.",
        )

    daily_average = current_spend / Decimal(days_elapsed)
    projected = round_money(daily_average * Decimal(days_in_month))
    active_days = len(
        {
            item.occurred_on
            for item in transactions
            if item.transaction_type == TransactionType.expense
            and item.occurred_on.year == month.year
            and item.occurred_on.month == month.month
        }
    )
    if active_days >= 14:
        confidence, margin = "high", Decimal("0.12")
    elif active_days >= 7:
        confidence, margin = "medium", Decimal("0.22")
    else:
        confidence, margin = "low", Decimal("0.35")

    return ForecastResult(
        current_spend=round_money(current_spend),
        projected_spend=projected,
        lower_bound=round_money(projected * (Decimal(1) - margin)),
        upper_bound=round_money(projected * (Decimal(1) + margin)),
        days_elapsed=days_elapsed,
        days_in_month=days_in_month,
        confidence=confidence,
        explanation=(
            f"Projection uses the observed daily average over {days_elapsed} days; "
            f"confidence is {confidence} because spending was recorded on {active_days} days."
        ),
    )
