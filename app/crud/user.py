"""CRUD operations for the User model.

This layer is responsible only for database I/O. No business logic lives here.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


async def get_user_by_id(db: AsyncSession, user_id: int) -> User | None:
    """Fetch a single user by primary key.

    Args:
        db: Active async database session.
        user_id: The user's primary key.

    Returns:
        The User instance or None if not found.
    """
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    """Fetch a single user by email address.

    Args:
        db: Active async database session.
        email: The email to search for.

    Returns:
        The User instance or None if not found.
    """
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_all_users(
    db: AsyncSession, skip: int = 0, limit: int = 100
) -> list[User]:
    """Return a paginated list of all users.

    Args:
        db: Active async database session.
        skip: Number of records to skip.
        limit: Maximum records to return.

    Returns:
        A list of User instances.
    """
    result = await db.execute(select(User).offset(skip).limit(limit))
    return list(result.scalars().all())


async def create_user(db: AsyncSession, payload: UserCreate) -> User:
    """Persist a new user after hashing their password.

    Args:
        db: Active async database session.
        payload: Validated UserCreate schema containing plain-text password.

    Returns:
        The newly created and flushed User instance.
    """
    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def update_user(db: AsyncSession, user: User, payload: UserUpdate) -> User:
    """Partially update mutable user fields.

    Args:
        db: Active async database session.
        user: The ORM instance to mutate.
        payload: Partial update schema; None fields are skipped.

    Returns:
        The updated User instance.
    """
    update_data = payload.model_dump(exclude_none=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    await db.flush()
    await db.refresh(user)
    return user


async def delete_user(db: AsyncSession, user: User) -> None:
    """Permanently delete a user and cascade their transactions.

    Args:
        db: Active async database session.
        user: The ORM instance to remove.
    """
    await db.delete(user)
    await db.flush()
