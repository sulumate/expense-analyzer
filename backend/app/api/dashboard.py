from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.dependencies import CurrentUser, DbSession
from app.models import Budget, Transaction, TransactionType
from app.schemas import (
    CategoryBreakdownItem,
    DailyTrendItem,
    DashboardSummary,
    MerchantSummary,
    TransactionResponse,
)
from app.seed import shift_month
from app.services.analytics import round_money
from app.services.categorization import category_catalog

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    db: DbSession,
    current_user: CurrentUser,
    month: Annotated[date | None, Query(description="First day of a month")] = None,
) -> DashboardSummary:
    selected_month = (month or date.today()).replace(day=1)
    previous_month = shift_month(selected_month, -1)
    next_month = shift_month(selected_month, 1)
    history = list(
        db.scalars(
            select(Transaction).where(
                Transaction.user_id == current_user.id,
                Transaction.occurred_on >= previous_month,
                Transaction.occurred_on < next_month,
            )
        )
    )
    current = [item for item in history if item.occurred_on >= selected_month]
    previous = [item for item in history if item.occurred_on < selected_month]

    total_expenses = sum(
        (item.amount for item in current if item.transaction_type == TransactionType.expense),
        start=Decimal(0),
    )
    total_income = sum(
        (item.amount for item in current if item.transaction_type == TransactionType.income),
        start=Decimal(0),
    )
    previous_expenses = sum(
        (item.amount for item in previous if item.transaction_type == TransactionType.expense),
        start=Decimal(0),
    )
    expense_change = (
        (total_expenses - previous_expenses) / previous_expenses * 100
        if previous_expenses
        else None
    )

    category_totals: dict[str, Decimal] = defaultdict(Decimal)
    merchant_totals: dict[str, Decimal] = defaultdict(Decimal)
    merchant_counts: dict[str, int] = defaultdict(int)
    daily: dict[date, dict[str, Decimal]] = defaultdict(
        lambda: {"expense": Decimal(0), "income": Decimal(0)}
    )
    for item in current:
        daily[item.occurred_on][item.transaction_type.value] += item.amount
        if item.transaction_type == TransactionType.expense:
            category_totals[item.category] += item.amount
            merchant_totals[item.merchant] += item.amount
            merchant_counts[item.merchant] += 1

    colors = {item["name"]: item["color"] for item in category_catalog()}
    category_breakdown = [
        CategoryBreakdownItem(
            category=category,
            amount=round_money(amount),
            percentage=(amount / total_expenses * 100).quantize(Decimal("0.1"))
            if total_expenses
            else Decimal(0),
            color=colors.get(category, "#929aaa"),
        )
        for category, amount in sorted(
            category_totals.items(), key=lambda item: item[1], reverse=True
        )
    ]

    cursor = selected_month
    daily_trend: list[DailyTrendItem] = []
    while cursor < next_month:
        values = daily[cursor]
        daily_trend.append(
            DailyTrendItem(
                date=cursor,
                expense=round_money(values["expense"]),
                income=round_money(values["income"]),
            )
        )
        cursor += timedelta(days=1)

    top_merchants = [
        MerchantSummary(
            merchant=merchant,
            amount=round_money(amount),
            transaction_count=merchant_counts[merchant],
        )
        for merchant, amount in sorted(
            merchant_totals.items(), key=lambda item: item[1], reverse=True
        )[:5]
    ]

    budgets = list(
        db.scalars(
            select(Budget).where(Budget.user_id == current_user.id, Budget.month == selected_month)
        )
    )
    budget_total = sum((budget.limit_amount for budget in budgets), start=Decimal(0))
    budget_spent = sum(
        (category_totals.get(budget.category, Decimal(0)) for budget in budgets),
        start=Decimal(0),
    )
    recent = list(
        db.scalars(
            select(Transaction)
            .where(Transaction.user_id == current_user.id)
            .order_by(Transaction.occurred_on.desc(), Transaction.created_at.desc())
            .limit(6)
        )
    )
    net_cash_flow = total_income - total_expenses
    return DashboardSummary(
        month=selected_month,
        total_expenses=round_money(total_expenses),
        total_income=round_money(total_income),
        net_cash_flow=round_money(net_cash_flow),
        previous_month_expenses=round_money(previous_expenses),
        expense_change_percent=expense_change.quantize(Decimal("0.1"))
        if expense_change is not None
        else None,
        budget_total=round_money(budget_total),
        budget_remaining=round_money(budget_total - budget_spent),
        savings_rate_percent=(net_cash_flow / total_income * 100).quantize(Decimal("0.1"))
        if total_income
        else None,
        category_breakdown=category_breakdown,
        daily_trend=daily_trend,
        top_merchants=top_merchants,
        recent_transactions=[TransactionResponse.model_validate(item) for item in recent],
    )
