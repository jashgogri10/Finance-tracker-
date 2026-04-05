"""CRUD operations for the Transaction model.

Pure database I/O — no analytics or business logic.
"""

from datetime import date

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.transaction import Transaction, TransactionCategory, TransactionType
from app.schemas.transaction import TransactionCreate, TransactionFilter, TransactionUpdate


async def get_transaction_by_id(
    db: AsyncSession, transaction_id: int
) -> Transaction | None:
    """Fetch a single transaction by its primary key.

    Args:
        db: Active async database session.
        transaction_id: The transaction's primary key.

    Returns:
        The Transaction instance or None.
    """
    result = await db.execute(
        select(Transaction).where(Transaction.id == transaction_id)
    )
    return result.scalar_one_or_none()


async def get_transactions(
    db: AsyncSession,
    filters: TransactionFilter,
    user_id: int | None = None,
) -> list[Transaction]:
    """Return a filtered and paginated list of transactions.

    Args:
        db: Active async database session.
        filters: Query-parameter filters including pagination.
        user_id: When provided, restrict results to this user's records only.
                 Admins/Analysts pass None to query across all users.

    Returns:
        A list of Transaction instances matching the filters.
    """
    conditions = []

    if user_id is not None:
        conditions.append(Transaction.user_id == user_id)
    if filters.start_date:
        conditions.append(Transaction.date >= filters.start_date)
    if filters.end_date:
        conditions.append(Transaction.date <= filters.end_date)
    if filters.category:
        conditions.append(Transaction.category == filters.category)
    if filters.type:
        conditions.append(Transaction.type == filters.type)
    if filters.min_amount is not None:
        conditions.append(Transaction.amount >= filters.min_amount)
    if filters.max_amount is not None:
        conditions.append(Transaction.amount <= filters.max_amount)

    stmt = (
        select(Transaction)
        .where(and_(*conditions) if conditions else True)
        .order_by(Transaction.date.desc(), Transaction.id.desc())
        .offset(filters.skip)
        .limit(filters.limit)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def create_transaction(
    db: AsyncSession, payload: TransactionCreate, user_id: int
) -> Transaction:
    """Persist a new transaction record.

    Args:
        db: Active async database session.
        payload: Validated creation schema.
        user_id: ID of the authenticated user creating the record.

    Returns:
        The newly created and flushed Transaction instance.
    """
    transaction = Transaction(
        user_id=user_id,
        amount=payload.amount,
        type=payload.type,
        category=payload.category,
        date=payload.date,
        description=payload.description,
    )
    db.add(transaction)
    await db.flush()
    await db.refresh(transaction)
    return transaction


async def update_transaction(
    db: AsyncSession, transaction: Transaction, payload: TransactionUpdate
) -> Transaction:
    """Partially update a transaction's mutable fields.

    Args:
        db: Active async database session.
        transaction: The ORM instance to mutate.
        payload: Partial update schema.

    Returns:
        The updated Transaction instance.
    """
    update_data = payload.model_dump(exclude_none=True)
    for field, value in update_data.items():
        setattr(transaction, field, value)
    await db.flush()
    await db.refresh(transaction)
    return transaction


async def delete_transaction(db: AsyncSession, transaction: Transaction) -> None:
    """Permanently delete a transaction record.

    Args:
        db: Active async database session.
        transaction: The ORM instance to remove.
    """
    await db.delete(transaction)
    await db.flush()


async def get_transactions_for_analytics(
    db: AsyncSession,
    user_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[Transaction]:
    """Fetch all transactions without pagination for aggregation purposes.

    Args:
        db: Active async database session.
        user_id: Optional user scope filter.
        start_date: Optional inclusive lower date bound.
        end_date: Optional inclusive upper date bound.

    Returns:
        All matching Transaction instances.
    """
    conditions = []
    if user_id is not None:
        conditions.append(Transaction.user_id == user_id)
    if start_date:
        conditions.append(Transaction.date >= start_date)
    if end_date:
        conditions.append(Transaction.date <= end_date)

    stmt = select(Transaction).where(
        and_(*conditions) if conditions else True
    ).order_by(Transaction.date.asc())

    result = await db.execute(stmt)
    return list(result.scalars().all())
