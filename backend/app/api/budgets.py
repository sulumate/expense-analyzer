import uuid
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import func, select

from app.dependencies import CurrentUser, DbSession
from app.models import Budget, Transaction, TransactionType
from app.schemas import BudgetResponse, BudgetUpsert
from app.seed import shift_month
from app.services.analytics import round_money

router = APIRouter(prefix="/budgets", tags=["budgets"])


def _budget_response(db: DbSession, budget: Budget) -> BudgetResponse:
    next_month = shift_month(budget.month, 1)
    spent = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == budget.user_id,
            Transaction.transaction_type == TransactionType.expense,
            Transaction.category == budget.category,
            Transaction.occurred_on >= budget.month,
            Transaction.occurred_on < next_month,
        )
    )
    spent_amount = Decimal(spent or 0)
    remaining = budget.limit_amount - spent_amount
    usage = spent_amount / budget.limit_amount * 100 if budget.limit_amount else Decimal(0)
    if usage >= 100:
        budget_status = "over"
    elif usage >= 80:
        budget_status = "warning"
    else:
        budget_status = "on_track"
    return BudgetResponse(
        id=budget.id,
        category=budget.category,
        month=budget.month,
        limit_amount=round_money(budget.limit_amount),
        spent_amount=round_money(spent_amount),
        remaining_amount=round_money(remaining),
        usage_percent=usage.quantize(Decimal("0.1")),
        status=budget_status,
    )


@router.get("", response_model=list[BudgetResponse])
def list_budgets(
    db: DbSession,
    current_user: CurrentUser,
    month: Annotated[date | None, Query(description="First day of the requested month")] = None,
) -> list[BudgetResponse]:
    selected_month = month or date.today().replace(day=1)
    if selected_month.day != 1:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="month must be the first day of a month",
        )
    budgets = list(
        db.scalars(
            select(Budget)
            .where(Budget.user_id == current_user.id, Budget.month == selected_month)
            .order_by(Budget.category)
        )
    )
    return [_budget_response(db, budget) for budget in budgets]


@router.put("", response_model=BudgetResponse)
def upsert_budget(
    payload: BudgetUpsert, db: DbSession, current_user: CurrentUser
) -> BudgetResponse:
    budget = db.scalar(
        select(Budget).where(
            Budget.user_id == current_user.id,
            Budget.category == payload.category,
            Budget.month == payload.month,
        )
    )
    if budget is None:
        budget = Budget(user_id=current_user.id, **payload.model_dump())
        db.add(budget)
    else:
        budget.limit_amount = payload.limit_amount
    db.commit()
    db.refresh(budget)
    return _budget_response(db, budget)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(budget_id: uuid.UUID, db: DbSession, current_user: CurrentUser) -> Response:
    budget = db.scalar(
        select(Budget).where(Budget.id == budget_id, Budget.user_id == current_user.id)
    )
    if budget is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found")
    db.delete(budget)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
