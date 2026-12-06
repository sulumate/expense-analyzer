import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import TransactionSource, TransactionType


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    preferred_currency: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class TransactionBase(BaseModel):
    transaction_type: TransactionType = TransactionType.expense
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    currency: str = Field(default="KZT", min_length=3, max_length=3)
    occurred_on: date
    merchant: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=300)
    category: str | None = Field(default=None, max_length=60)
    note: str = Field(default="", max_length=500)

    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, value: str) -> str:
        return value.upper()

    @field_validator("merchant", "description", "note")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    transaction_type: TransactionType | None = None
    amount: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    occurred_on: date | None = None
    merchant: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=300)
    category: str | None = Field(default=None, min_length=1, max_length=60)
    note: str | None = Field(default=None, max_length=500)

    @field_validator("currency")
    @classmethod
    def uppercase_optional_currency(cls, value: str | None) -> str | None:
        return value.upper() if value is not None else None


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    transaction_type: TransactionType
    amount: Decimal
    currency: str
    occurred_on: date
    merchant: str
    description: str
    category: str
    categorization_confidence: Decimal
    source: TransactionSource
    note: str
    created_at: datetime
    updated_at: datetime


class Pagination(BaseModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int


class TransactionListResponse(BaseModel):
    items: list[TransactionResponse]
    pagination: Pagination


class ImportError(BaseModel):
    row: int
    message: str


class ImportResult(BaseModel):
    job_id: uuid.UUID
    filename: str
    total_rows: int
    imported_rows: int
    duplicate_rows: int
    invalid_rows: int
    errors: list[ImportError]


class CategoryInfo(BaseModel):
    name: str
    color: str
    icon: str


class CategoryRuleCreate(BaseModel):
    keyword: str = Field(min_length=2, max_length=80)
    category: str = Field(min_length=1, max_length=60)


class CategoryRuleResponse(CategoryRuleCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    priority: int


class BudgetUpsert(BaseModel):
    category: str = Field(min_length=1, max_length=60)
    month: date
    limit_amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)

    @field_validator("month")
    @classmethod
    def require_first_day(cls, value: date) -> date:
        if value.day != 1:
            raise ValueError("month must be the first day of a month")
        return value


class BudgetResponse(BaseModel):
    id: uuid.UUID
    category: str
    month: date
    limit_amount: Decimal
    spent_amount: Decimal
    remaining_amount: Decimal
    usage_percent: Decimal
    status: str


class CategoryBreakdownItem(BaseModel):
    category: str
    amount: Decimal
    percentage: Decimal
    color: str


class DailyTrendItem(BaseModel):
    date: date
    expense: Decimal
    income: Decimal


class MerchantSummary(BaseModel):
    merchant: str
    amount: Decimal
    transaction_count: int


class DashboardSummary(BaseModel):
    month: date
    total_expenses: Decimal
    total_income: Decimal
    net_cash_flow: Decimal
    previous_month_expenses: Decimal
    expense_change_percent: Decimal | None
    budget_total: Decimal
    budget_remaining: Decimal
    savings_rate_percent: Decimal | None
    category_breakdown: list[CategoryBreakdownItem]
    daily_trend: list[DailyTrendItem]
    top_merchants: list[MerchantSummary]
    recent_transactions: list[TransactionResponse]


class AnomalyInsight(BaseModel):
    transaction_id: uuid.UUID
    merchant: str
    category: str
    occurred_on: date
    amount: Decimal
    score: Decimal
    explanation: str


class RecurringInsight(BaseModel):
    merchant: str
    category: str
    typical_amount: Decimal
    occurrences: int
    interval_days: int
    next_expected_on: date
    confidence: str


class ForecastInsight(BaseModel):
    current_spend: Decimal
    projected_spend: Decimal
    lower_bound: Decimal
    upper_bound: Decimal
    days_elapsed: int
    days_in_month: int
    confidence: str
    explanation: str


class SmartTip(BaseModel):
    id: str
    severity: str
    title: str
    message: str


class InsightsResponse(BaseModel):
    month: date
    anomalies: list[AnomalyInsight]
    recurring_payments: list[RecurringInsight]
    forecast: ForecastInsight
    tips: list[SmartTip]
