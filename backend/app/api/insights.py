from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.dependencies import CurrentUser, DbSession
from app.models import Budget, Transaction, TransactionType
from app.schemas import (
    AnomalyInsight,
    ForecastInsight,
    InsightsResponse,
    RecurringInsight,
    SmartTip,
)
from app.seed import shift_month
from app.services.analytics import detect_anomalies, detect_recurring, forecast_month
from app.services.categorization import normalize_text

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("", response_model=InsightsResponse)
def spending_insights(
    db: DbSession,
    current_user: CurrentUser,
    month: Annotated[date | None, Query(description="First day of a month")] = None,
) -> InsightsResponse:
    selected_month = (month or date.today()).replace(day=1)
    history_start = shift_month(selected_month, -5)
    next_month = shift_month(selected_month, 1)
    transactions = list(
        db.scalars(
            select(Transaction)
            .where(
                Transaction.user_id == current_user.id,
                Transaction.occurred_on >= history_start,
                Transaction.occurred_on < next_month,
            )
            .order_by(Transaction.occurred_on)
        )
    )
    recurring = detect_recurring(transactions)
    recurring_merchants = {normalize_text(item.merchant) for item in recurring}
    anomalies = [
        item
        for item in detect_anomalies(transactions)
        if normalize_text(item.merchant) not in recurring_merchants
    ]
    forecast = forecast_month(transactions, selected_month)

    budget_total = sum(
        db.scalars(
            select(Budget.limit_amount).where(
                Budget.user_id == current_user.id, Budget.month == selected_month
            )
        ),
        start=Decimal(0),
    )
    current_income = sum(
        (
            item.amount
            for item in transactions
            if item.transaction_type == TransactionType.income
            and selected_month <= item.occurred_on < next_month
        ),
        start=Decimal(0),
    )

    tips: list[SmartTip] = []
    if budget_total and forecast.projected_spend > budget_total:
        difference = forecast.projected_spend - budget_total
        tips.append(
            SmartTip(
                id="forecast-over-budget",
                severity="warning",
                title="Projected to exceed your plans",
                message=(
                    f"At the current pace, spending may finish ₸{difference:,.0f} "
                    "over your category budgets."
                ),
            )
        )
    if anomalies:
        tips.append(
            SmartTip(
                id="review-anomalies",
                severity="attention",
                title="Unusual payments need a quick review",
                message=(
                    f"We found {len(anomalies)} payments far above your normal spending pattern."
                ),
            )
        )
    recurring_total = sum((item.typical_amount for item in recurring), start=Decimal(0))
    if recurring_total:
        tips.append(
            SmartTip(
                id="recurring-total",
                severity="info",
                title="Know your monthly commitments",
                message=(
                    "Detected recurring payments add up to about "
                    f"₸{recurring_total:,.0f} per month."
                ),
            )
        )
    if current_income and forecast.projected_spend < current_income:
        projected_savings = current_income - forecast.projected_spend
        tips.append(
            SmartTip(
                id="positive-cash-flow",
                severity="success",
                title="You are on track to save",
                message=(
                    f"Your current pace leaves roughly ₸{projected_savings:,.0f} "
                    "of this month's income."
                ),
            )
        )
    if not tips:
        tips.append(
            SmartTip(
                id="add-more-data",
                severity="info",
                title="Build a clearer spending picture",
                message="Import a bank CSV or add several transactions to unlock more insights.",
            )
        )

    return InsightsResponse(
        month=selected_month,
        anomalies=[AnomalyInsight(**item.__dict__) for item in anomalies],
        recurring_payments=[RecurringInsight(**item.__dict__) for item in recurring],
        forecast=ForecastInsight(**forecast.__dict__),
        tips=tips,
    )
