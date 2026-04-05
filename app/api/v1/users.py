"""User management endpoints (Admin-only)."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import get_current_user, require_admin
from app.core.exceptions import NotFoundError
from app.database import get_db
from app import crud
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/",
    response_model=list[UserResponse],
    summary="List all users (Admin only)",
    dependencies=[Depends(require_admin)],
)
async def list_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: int = 0,
    limit: int = 50,
) -> list[UserResponse]:
    """Return a paginated list of all registered users.

    Args:
        db: Injected async database session.
        skip: Pagination offset.
        limit: Maximum number of records to return.

    Returns:
        A list of public user profiles.
    """
    users = await crud.get_all_users(db, skip=skip, limit=limit)
    return [UserResponse.model_validate(u) for u in users]


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get a user by ID (Admin only)",
    dependencies=[Depends(require_admin)],
)
async def get_user(
    user_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    """Fetch a single user's profile by their primary key.

    Args:
        user_id: The target user's ID.
        db: Injected async database session.

    Returns:
        The user's public profile.

    Raises:
        NotFoundError: If no user with that ID exists.
    """
    user = await crud.get_user_by_id(db, user_id)
    if not user:
        raise NotFoundError("User")
    return UserResponse.model_validate(user)


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update a user's role or status (Admin only)",
    dependencies=[Depends(require_admin)],
)
async def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    """Partially update a user's mutable fields (role, is_active, full_name).

    Args:
        user_id: The target user's ID.
        payload: Partial update body.
        db: Injected async database session.

    Returns:
        The updated user profile.

    Raises:
        NotFoundError: If no user with that ID exists.
    """
    user = await crud.get_user_by_id(db, user_id)
    if not user:
        raise NotFoundError("User")
    updated = await crud.update_user(db, user, payload)
    return UserResponse.model_validate(updated)


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a user (Admin only)",
    dependencies=[Depends(require_admin)],
)
async def delete_user(
    user_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Permanently delete a user and all their transactions (cascade).

    Args:
        user_id: The target user's ID.
        current_user: Injected authenticated admin.
        db: Injected async database session.

    Raises:
        NotFoundError: If no user with that ID exists.
    """
    from app.core.exceptions import ForbiddenError
    if user_id == current_user.id:
        raise ForbiddenError("Admins cannot delete their own account.")
    user = await crud.get_user_by_id(db, user_id)
    if not user:
        raise NotFoundError("User")
    await crud.delete_user(db, user)
