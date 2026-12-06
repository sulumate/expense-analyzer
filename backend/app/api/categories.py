import uuid

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.dependencies import CurrentUser, DbSession
from app.models import CategoryRule
from app.schemas import CategoryInfo, CategoryRuleCreate, CategoryRuleResponse
from app.services.categorization import category_catalog

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryInfo])
def list_categories() -> list[dict[str, str]]:
    return category_catalog()


@router.get("/rules", response_model=list[CategoryRuleResponse])
def list_rules(db: DbSession, current_user: CurrentUser) -> list[CategoryRule]:
    return list(
        db.scalars(
            select(CategoryRule)
            .where(CategoryRule.user_id == current_user.id)
            .order_by(CategoryRule.priority, CategoryRule.keyword)
        )
    )


@router.post("/rules", response_model=CategoryRuleResponse, status_code=status.HTTP_201_CREATED)
def create_rule(
    payload: CategoryRuleCreate, db: DbSession, current_user: CurrentUser
) -> CategoryRule:
    rule = CategoryRule(
        user_id=current_user.id,
        keyword=payload.keyword.strip().casefold(),
        category=payload.category.strip(),
    )
    db.add(rule)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A rule for this keyword already exists",
        ) from None
    db.refresh(rule)
    return rule


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(rule_id: uuid.UUID, db: DbSession, current_user: CurrentUser) -> Response:
    rule = db.scalar(
        select(CategoryRule).where(
            CategoryRule.id == rule_id,
            CategoryRule.user_id == current_user.id,
        )
    )
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category rule not found")
    db.delete(rule)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
