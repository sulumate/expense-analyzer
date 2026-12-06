import csv
import hashlib
import io
import json
import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    CategoryRule,
    ImportJob,
    Transaction,
    TransactionSource,
    TransactionType,
    User,
)
from app.services.categorization import categorize

MAX_IMPORT_BYTES = 2 * 1024 * 1024
MAX_IMPORT_ROWS = 5_000

COLUMN_ALIASES = {
    "date": {"date", "transaction date", "дата", "күні"},
    "merchant": {"merchant", "description", "details", "назначение", "описание", "магазин"},
    "amount": {"amount", "sum", "сумма", "сомасы"},
    "category": {"category", "категория", "санат"},
    "type": {"type", "transaction type", "тип", "түрі"},
}


@dataclass(frozen=True)
class ParsedRow:
    occurred_on: datetime
    merchant: str
    amount: Decimal
    transaction_type: TransactionType
    category: str | None


def transaction_fingerprint(
    user_id: uuid.UUID,
    occurred_on: datetime,
    merchant: str,
    amount: Decimal,
    transaction_type: TransactionType,
) -> str:
    value = "|".join(
        (
            str(user_id),
            occurred_on.date().isoformat(),
            " ".join(merchant.casefold().split()),
            f"{amount.quantize(Decimal('0.01')):.2f}",
            transaction_type.value,
        )
    )
    return hashlib.sha256(value.encode()).hexdigest()


def _find_columns(fieldnames: Sequence[str] | None) -> dict[str, str]:
    if not fieldnames:
        raise ValueError("The CSV file does not contain a header row")
    normalized = {name.strip().casefold(): name for name in fieldnames}
    mapping: dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                mapping[canonical] = normalized[alias]
                break
    missing = {"date", "merchant", "amount"} - mapping.keys()
    if missing:
        names = ", ".join(sorted(missing))
        raise ValueError(f"Missing required CSV columns: {names}")
    return mapping


def _parse_date(raw: str) -> datetime:
    value = raw.strip()
    for date_format in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(value, date_format)
        except ValueError:
            continue
    raise ValueError("date must use YYYY-MM-DD, DD.MM.YYYY or DD/MM/YYYY")


def _parse_amount(raw: str) -> Decimal:
    compact = re.sub(r"[^0-9,.-]", "", raw.strip())
    if compact.count(",") == 1 and "." not in compact:
        compact = compact.replace(",", ".")
    elif "," in compact and "." in compact:
        compact = compact.replace(",", "")
    try:
        amount = Decimal(compact)
    except InvalidOperation as error:
        raise ValueError("amount is not a valid number") from error
    if amount == 0:
        raise ValueError("amount must not be zero")
    return amount


def _parse_type(raw: str, amount: Decimal) -> TransactionType:
    normalized = raw.strip().casefold()
    income_values = {"income", "credit", "доход", "поступление", "кіріс"}
    expense_values = {"expense", "debit", "расход", "покупка", "шығыс"}
    if normalized in income_values:
        return TransactionType.income
    if normalized in expense_values or amount < 0:
        return TransactionType.expense
    return TransactionType.expense


def _parse_row(row: dict[str, str], mapping: dict[str, str]) -> ParsedRow:
    amount = _parse_amount(row[mapping["amount"]])
    type_raw = row.get(mapping.get("type", ""), "")
    transaction_type = _parse_type(type_raw, amount)
    category_raw = row.get(mapping.get("category", ""), "").strip()
    merchant = row[mapping["merchant"]].strip()
    if not merchant:
        raise ValueError("merchant or description is required")
    return ParsedRow(
        occurred_on=_parse_date(row[mapping["date"]]),
        merchant=merchant,
        amount=abs(amount),
        transaction_type=transaction_type,
        category=category_raw or None,
    )


def import_csv(db: Session, user: User, filename: str, content: bytes) -> ImportJob:
    if len(content) > MAX_IMPORT_BYTES:
        raise ValueError("CSV file is larger than the 2 MB limit")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("CSV file must use UTF-8 encoding") from error

    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    mapping = _find_columns(reader.fieldnames)

    existing = set(
        db.scalars(
            select(Transaction.fingerprint).where(
                Transaction.user_id == user.id, Transaction.fingerprint.is_not(None)
            )
        )
    )
    rules = list(
        db.scalars(
            select(CategoryRule)
            .where(CategoryRule.user_id == user.id)
            .order_by(CategoryRule.priority)
        )
    )
    errors: list[dict[str, int | str]] = []
    imported = duplicates = invalid = total = 0

    for row_number, row in enumerate(reader, start=2):
        total += 1
        if total > MAX_IMPORT_ROWS:
            raise ValueError(f"CSV file contains more than {MAX_IMPORT_ROWS:,} data rows")
        try:
            parsed = _parse_row(row, mapping)
            fingerprint = transaction_fingerprint(
                user.id,
                parsed.occurred_on,
                parsed.merchant,
                parsed.amount,
                parsed.transaction_type,
            )
            if fingerprint in existing:
                duplicates += 1
                continue
            category, confidence = categorize(parsed.merchant, custom_rules=rules)
            if parsed.category:
                category, confidence = parsed.category, Decimal("1.000")
            db.add(
                Transaction(
                    user_id=user.id,
                    transaction_type=parsed.transaction_type,
                    amount=parsed.amount,
                    currency=user.preferred_currency,
                    occurred_on=parsed.occurred_on.date(),
                    merchant=parsed.merchant,
                    category=category,
                    categorization_confidence=confidence,
                    source=TransactionSource.csv_import,
                    fingerprint=fingerprint,
                )
            )
            existing.add(fingerprint)
            imported += 1
        except (KeyError, ValueError) as error:
            invalid += 1
            if len(errors) < 20:
                errors.append({"row": row_number, "message": str(error)})

    job = ImportJob(
        user_id=user.id,
        filename=filename,
        total_rows=total,
        imported_rows=imported,
        duplicate_rows=duplicates,
        invalid_rows=invalid,
        errors_json=json.dumps(errors, ensure_ascii=False),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job
