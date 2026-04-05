"""FastAPI dependencies for authentication and role-based access control."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.database import get_db
from app.models.user import User, UserRole

_oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(_oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """FastAPI dependency that resolves the authenticated user from a JWT.

    Decodes the bearer token, validates it, then loads the User from the DB.

    Args:
        token: Raw JWT string extracted from the Authorization header.
        db: Injected async database session.

    Returns:
        The authenticated and active User ORM instance.

    Raises:
        UnauthorizedError: If the token is invalid, expired, or the user is
                           not found / deactivated.
    """
    token_data = decode_access_token(token)
    if token_data is None or token_data.user_id is None:
        raise UnauthorizedError("Could not validate credentials.")

    user = await crud.get_user_by_id(db, token_data.user_id)
    if not user:
        raise UnauthorizedError("User not found.")
    if not user.is_active:
        raise UnauthorizedError("Account is deactivated.")
    return user


class RoleChecker:
    """Callable FastAPI dependency that enforces minimum role requirements.

    Usage::

        require_admin = RoleChecker([UserRole.ADMIN])

        @router.delete("/{id}", dependencies=[Depends(require_admin)])
        async def delete_resource(...):
            ...

    Attributes:
        allowed_roles: Roles that are permitted to access the guarded endpoint.
    """

    def __init__(self, allowed_roles: list[UserRole]) -> None:
        """Configure the checker with the set of permitted roles.

        Args:
            allowed_roles: List of UserRole values that may access the route.
        """
        self.allowed_roles = allowed_roles

    def __call__(
        self,
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        """Verify the current user's role against the allowed list.

        Args:
            current_user: Resolved authenticated user from get_current_user.

        Returns:
            The current User if their role is permitted.

        Raises:
            ForbiddenError: If the user's role is not in the allowed list.
        """
        if current_user.role not in self.allowed_roles:
            raise ForbiddenError(
                f"Required role(s): {[r.value for r in self.allowed_roles]}. "
                f"Your role: {current_user.role.value}."
            )
        return current_user


# Pre-built role guards for use as route dependencies
require_viewer_or_above = RoleChecker(
    [UserRole.VIEWER, UserRole.ANALYST, UserRole.ADMIN]
)
require_analyst_or_above = RoleChecker([UserRole.ANALYST, UserRole.ADMIN])
require_admin = RoleChecker([UserRole.ADMIN])
