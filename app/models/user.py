"""User domain model."""

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserRole(str, enum.Enum):
    """RBAC roles available in the system.

    Attributes:
        VIEWER: Read-only access to own transactions.
        ANALYST: Read access plus analytics/reporting endpoints.
        ADMIN: Full access including user management and all records.
    """

    VIEWER = "viewer"
    ANALYST = "analyst"
    ADMIN = "admin"


class User(Base):
    """ORM model representing a registered application user.

    Attributes:
        id: Auto-incremented primary key.
        email: Unique email address used for login.
        hashed_password: bcrypt-hashed password string.
        full_name: Optional display name.
        role: RBAC role assigned to the user.
        is_active: Soft-delete / account suspension flag.
        created_at: UTC timestamp of account creation.
        transactions: Back-reference to this user's transactions.
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole), default=UserRole.VIEWER, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    transactions: Mapped[list["Transaction"]] = relationship(  # noqa: F821
        "Transaction", back_populates="owner", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r} role={self.role}>"
