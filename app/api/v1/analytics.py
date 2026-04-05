"""Analytics endpoints — Analyst and Admin roles only."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import get_current_user, require_analyst_or_above
from app.database import get_db
from app.models.transaction import TransactionType
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsDashboard,
    BalanceSummary,
    CategoryBreakdown,
    MonthlySummary,
)
from app.services.finance import FinanceService

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
    dependencies=[Depends(require_analyst_or_above)],
)


@router.get(
    "/balance",
    response_model=BalanceSummary,
    summary="Net balance summary (Analyst+)",
)
async def get_balance(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
) -> BalanceSummary:
    """Return total income, total expenses, and net balance.

    - **Analysts** see their own transactions only.
    - **Admins** see all users' transactions.

    Args:
        db: Injected async database session.
        current_user: Authenticated Analyst or Admin.
        start_date: Optional inclusive lower date bound.
        end_date: Optional inclusive upper date bound.

    Returns:
        BalanceSummary with totals and net balance.
    """
    service = FinanceService(db, current_user)
    return await service.get_balance_summary(start_date=start_date, end_date=end_date)


@router.get(
    "/breakdown",
    response_model=list[CategoryBreakdown],
    summary="Per-category spending/income breakdown (Analyst+)",
)
async def get_category_breakdown(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    type: TransactionType = Query(
        default=TransactionType.EXPENSE,
        description="Breakdown for 'income' or 'expense'.",
    ),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
) -> list[CategoryBreakdown]:
    """Return per-category aggregated totals and percentage shares.

    Sorted from largest to smallest by total amount.

    Args:
        db: Injected async database session.
        current_user: Authenticated Analyst or Admin.
        type: Whether to break down income or expense transactions.
        start_date: Optional inclusive lower date bound.
        end_date: Optional inclusive upper date bound.

    Returns:
        List of CategoryBreakdown items sorted by total descending.
    """
    service = FinanceService(db, current_user)
    return await service.get_category_breakdown(
        transaction_type=type,
        start_date=start_date,
        end_date=end_date,
    )


@router.get(
    "/monthly",
    response_model=list[MonthlySummary],
    summary="Month-by-month financial history (Analyst+)",
)
async def get_monthly_summaries(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    year: int | None = Query(default=None, ge=2000, le=2100),
) -> list[MonthlySummary]:
    """Return income, expenses, and net balance grouped by calendar month.

    Args:
        db: Injected async database session.
        current_user: Authenticated Analyst or Admin.
        year: Optional year to restrict to a single year's months.

    Returns:
        Chronologically ordered list of MonthlySummary items.
    """
    service = FinanceService(db, current_user)
    return await service.get_monthly_summaries(year=year)


@router.get(
    "/dashboard",
    response_model=AnalyticsDashboard,
    summary="Full analytics dashboard (Analyst+)",
)
async def get_dashboard(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> AnalyticsDashboard:
    """Return a comprehensive analytics dashboard combining all views.

    Includes balance summary, income/expense breakdowns, and monthly history.

    Args:
        db: Injected async database session.
        current_user: Authenticated Analyst or Admin.

    Returns:
        Full AnalyticsDashboard payload.
    """
    service = FinanceService(db, current_user)
    return await service.get_full_dashboard()
