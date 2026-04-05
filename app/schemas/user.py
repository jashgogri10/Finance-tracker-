"""Pydantic v2 schemas for User request/response validation."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.user import UserRole


class UserBase(BaseModel):
    """Shared fields for all user-related schemas."""

    email: EmailStr
    full_name: str | None = Field(default=None, max_length=100)


class UserCreate(UserBase):
    """Schema for registering a new user.

    Attributes:
        password: Plain-text password (min 8 chars); hashed before storage.
        role: Assigned RBAC role (Admin-only on real deployments).
    """

    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.VIEWER


class UserUpdate(BaseModel):
    """Schema for partially updating a user profile.

    All fields are optional — only provided fields are updated.
    """

    full_name: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None
    role: UserRole | None = None


class UserResponse(UserBase):
    """Public-safe representation of a user (no password hash).

    Attributes:
        id: Database primary key.
        role: RBAC role.
        is_active: Account status.
        created_at: Registration timestamp.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    role: UserRole
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT authentication token payload returned after login.

    Attributes:
        access_token: Signed JWT string.
        token_type: Always "bearer".
        user: Embedded user details for convenience.
    """

    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class TokenData(BaseModel):
    """Internal model for decoded JWT claims.

    Attributes:
        user_id: Subject claim — maps to User.id.
        role: Role embedded in the token for fast permission checks.
    """

    user_id: int | None = None
    role: UserRole | None = None
