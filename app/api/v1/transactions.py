"""Transaction CRUD endpoints with filtering support."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import get_current_user, require_viewer_or_above
from app.database import get_db
from app.models.transaction import TransactionCategory, TransactionType
from app.models.user import User
from app.schemas.transaction import (
    TransactionCreate,
    TransactionFilter,
    TransactionResponse,
    TransactionUpdate,
)
from app.services.finance import FinanceService
from datetime import date

router = APIRouter(
    prefix="/transactions",
    tags=["Transactions"],
    dependencies=[Depends(require_viewer_or_above)],
)


@router.get(
    "/",
    response_model=list[TransactionResponse],
    summary="List transactions with optional filters",
)
async def list_transactions(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    start_date: date | None = Query(default=None, description="Filter from date (YYYY-MM-DD)"),
    end_date: date | None = Query(default=None, description="Filter to date (YYYY-MM-DD)"),
    category: TransactionCategory | None = Query(default=None),
    type: TransactionType | None = Query(default=None, alias="type"),
    min_amount: float | None = Query(default=None, gt=0),
    max_amount: float | None = Query(default=None, gt=0),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[TransactionResponse]:
    """Retrieve a filtered, paginated list of transactions.

    - **Viewers/Analysts**: only their own transactions are returned.
    - **Admins**: all users' transactions are returned.

    Args:
        db: Injected async database session.
        current_user: Authenticated user from JWT.
        start_date: Inclusive lower bound on transaction date.
        end_date: Inclusive upper bound on transaction date.
        category: Filter by a specific category.
        type: Filter by income or expense.
        min_amount: Minimum amount filter.
        max_amount: Maximum amount filter.
        skip: Pagination offset.
        limit: Maximum records to return.

    Returns:
        Filtered list of TransactionResponse objects.
    """
    filters = TransactionFilter(
        start_date=start_date,
        end_date=end_date,
        category=category,
        type=type,
        min_amount=min_amount,
        max_amount=max_amount,
        skip=skip,
        limit=limit,
    )
    service = FinanceService(db, current_user)
    return await service.list_transactions(filters)


@router.post(
    "/",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new financial record",
)
async def create_transaction(
    payload: TransactionCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TransactionResponse:
    """Record a new income or expense transaction.

    The transaction is automatically assigned to the authenticated user.

    Args:
        payload: Validated transaction creation body.
        db: Injected async database session.
        current_user: Authenticated user from JWT.

    Returns:
        The created TransactionResponse.
    """
    service = FinanceService(db, current_user)
    return await service.create_transaction(payload)


@router.get(
    "/{transaction_id}",
    response_model=TransactionResponse,
    summary="Get a single transaction by ID",
)
async def get_transaction(
    transaction_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TransactionResponse:
    """Fetch a single transaction by primary key.

    Non-Admin users can only fetch their own records.

    Args:
        transaction_id: The transaction's primary key.
        db: Injected async database session.
        current_user: Authenticated user from JWT.

    Returns:
        The matching TransactionResponse.

    Raises:
        404: If not found.
        403: If the user doesn't own the record and isn't Admin.
    """
    service = FinanceService(db, current_user)
    return await service.get_transaction(transaction_id)


@router.patch(
    "/{transaction_id}",
    response_model=TransactionResponse,
    summary="Partially update a transaction",
)
async def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TransactionResponse:
    """Partially update a transaction's fields.

    Only the transaction owner or an Admin can update a record.
    Analysts have read-only access.

    Args:
        transaction_id: The transaction's primary key.
        payload: Partial update body.
        db: Injected async database session.
        current_user: Authenticated user from JWT.

    Returns:
        The updated TransactionResponse.
    """
    service = FinanceService(db, current_user)
    return await service.update_transaction(transaction_id, payload)


@router.delete(
    "/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a transaction (Admin only)",
)
async def delete_transaction(
    transaction_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    """Permanently delete a transaction.

    Only Admins and the owning user (non-Viewer) can delete.
    Viewers attempting deletion receive a 403.

    Args:
        transaction_id: The transaction's primary key.
        db: Injected async database session.
        current_user: Authenticated user from JWT.

    Raises:
        403: If the user is a Viewer.
        404: If the transaction is not found.
    """
    service = FinanceService(db, current_user)
    await service.delete_transaction(transaction_id)
