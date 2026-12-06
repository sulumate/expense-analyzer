import csv
import io
import json
import math
import uuid
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import Select, func, or_, select

from app.dependencies import CurrentUser, DbSession
from app.models import CategoryRule, Transaction, TransactionSource, TransactionType
from app.schemas import (
    ImportError,
    ImportResult,
    Pagination,
    TransactionCreate,
    TransactionListResponse,
    TransactionResponse,
    TransactionUpdate,
)
from app.services.categorization import categorize
from app.services.importer import import_csv

router = APIRouter(prefix="/transactions", tags=["transactions"])


def _owned_transaction(db: DbSession, user_id: uuid.UUID, transaction_id: uuid.UUID) -> Transaction:
    transaction = db.scalar(
        select(Transaction).where(
            Transaction.id == transaction_id,
            Transaction.user_id == user_id,
        )
    )
    if transaction is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return transaction


def _filtered_query(
    user_id: uuid.UUID,
    search: str | None,
    category: str | None,
    transaction_type: TransactionType | None,
    start_date: date | None,
    end_date: date | None,
) -> Select[Transaction]:
    query = select(Transaction).where(Transaction.user_id == user_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            or_(Transaction.merchant.ilike(pattern), Transaction.description.ilike(pattern))
        )
    if category:
        query = query.where(Transaction.category == category)
    if transaction_type:
        query = query.where(Transaction.transaction_type == transaction_type)
    if start_date:
        query = query.where(Transaction.occurred_on >= start_date)
    if end_date:
        query = query.where(Transaction.occurred_on <= end_date)
    return query


@router.get("", response_model=TransactionListResponse)
def list_transactions(
    db: DbSession,
    current_user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: str | None = None,
    category: str | None = None,
    transaction_type: TransactionType | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> TransactionListResponse:
    query = _filtered_query(
        current_user.id, search, category, transaction_type, start_date, end_date
    )
    total_items = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(
        db.scalars(
            query.order_by(Transaction.occurred_on.desc(), Transaction.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    return TransactionListResponse(
        items=[TransactionResponse.model_validate(item) for item in items],
        pagination=Pagination(
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=math.ceil(total_items / page_size) if total_items else 0,
        ),
    )


@router.post("", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate, db: DbSession, current_user: CurrentUser
) -> Transaction:
    rules = list(
        db.scalars(
            select(CategoryRule)
            .where(CategoryRule.user_id == current_user.id)
            .order_by(CategoryRule.priority)
        )
    )
    category, confidence = categorize(payload.merchant, payload.description, rules)
    if payload.category:
        category, confidence = payload.category, Decimal("1.000")

    transaction = Transaction(
        user_id=current_user.id,
        transaction_type=payload.transaction_type,
        amount=payload.amount,
        currency=payload.currency,
        occurred_on=payload.occurred_on,
        merchant=payload.merchant,
        description=payload.description,
        category=category,
        categorization_confidence=confidence,
        source=TransactionSource.manual,
        note=payload.note,
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


@router.get("/export.csv", response_class=StreamingResponse)
def export_transactions(db: DbSession, current_user: CurrentUser) -> StreamingResponse:
    transactions = list(
        db.scalars(
            select(Transaction)
            .where(Transaction.user_id == current_user.id)
            .order_by(Transaction.occurred_on.desc())
        )
    )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "merchant", "amount", "currency", "type", "category", "note"])
    for item in transactions:
        writer.writerow(
            [
                item.occurred_on.isoformat(),
                item.merchant,
                item.amount,
                item.currency,
                item.transaction_type.value,
                item.category,
                item.note,
            ]
        )
    headers = {"Content-Disposition": 'attachment; filename="tengewise-transactions.csv"'}
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv", headers=headers)


@router.post("/import", response_model=ImportResult, status_code=status.HTTP_201_CREATED)
def upload_csv(
    db: DbSession,
    current_user: CurrentUser,
    file: Annotated[UploadFile, File(description="UTF-8 CSV bank statement")],
) -> ImportResult:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Upload a CSV file"
        )
    try:
        job = import_csv(db, current_user, file.filename, file.file.read())
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)
        ) from None
    errors = [ImportError.model_validate(item) for item in json.loads(job.errors_json)]
    return ImportResult(
        job_id=job.id,
        filename=job.filename,
        total_rows=job.total_rows,
        imported_rows=job.imported_rows,
        duplicate_rows=job.duplicate_rows,
        invalid_rows=job.invalid_rows,
        errors=errors,
    )


@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> Transaction:
    return _owned_transaction(db, current_user.id, transaction_id)


@router.patch("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    transaction_id: uuid.UUID,
    payload: TransactionUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> Transaction:
    transaction = _owned_transaction(db, current_user.id, transaction_id)
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(transaction, field, value)

    should_recategorize = (
        bool({"merchant", "description"} & changes.keys()) and "category" not in changes
    )
    if should_recategorize:
        rules = list(
            db.scalars(select(CategoryRule).where(CategoryRule.user_id == current_user.id))
        )
        transaction.category, transaction.categorization_confidence = categorize(
            transaction.merchant, transaction.description, rules
        )
    db.commit()
    db.refresh(transaction)
    return transaction


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> Response:
    transaction = _owned_transaction(db, current_user.id, transaction_id)
    db.delete(transaction)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
