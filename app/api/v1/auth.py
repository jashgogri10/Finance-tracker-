"""Authentication endpoints: register and login."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.user import TokenResponse, UserCreate, UserResponse
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def register(
    payload: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    """Create a new user account.

    - The password is hashed with bcrypt before storage.
    - Default role is **Viewer** unless specified.

    Args:
        payload: Registration data (email, password, optional full_name, role).
        db: Injected async database session.

    Returns:
        The created user's public profile.
    """
    service = AuthService(db)
    user = await service.register(payload)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Obtain a JWT access token",
)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    """Authenticate with email + password and receive a JWT.

    The token is valid for the configured ``ACCESS_TOKEN_EXPIRE_MINUTES`` period.

    Args:
        form_data: OAuth2 password flow form (username = email, password).
        db: Injected async database session.

    Returns:
        A TokenResponse containing the signed JWT and user details.
    """
    service = AuthService(db)
    return await service.login(form_data.username, form_data.password)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the current authenticated user's profile",
)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    """Return the profile of the currently authenticated user.

    Args:
        current_user: Injected via the JWT dependency.

    Returns:
        The user's public profile (no password hash).
    """
    return UserResponse.model_validate(current_user)
