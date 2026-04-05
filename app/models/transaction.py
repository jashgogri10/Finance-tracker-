"""Transaction domain model."""

import enum
from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TransactionType(str, enum.Enum):
    """Classifies a financial record as income or an expense.

    Attributes:
        INCOME: Money received (salary, freelance, dividends, etc.).
        EXPENSE: Money spent (rent, groceries, utilities, etc.).
    """

    INCOME = "income"
    EXPENSE = "expense"


class TransactionCategory(str, enum.Enum):
    """Standardised categories for budgeting and analytics grouping.

    Attributes:
        SALARY: Regular employment income.
        FREELANCE: Contract / side-hustle income.
        INVESTMENT: Returns from stocks, crypto, or real estate.
        FOOD: Groceries, dining, and delivery.
        TRANSPORT: Fuel, public transit, ride-sharing.
        HOUSING: Rent, mortgage, utilities, maintenance.
        HEALTHCARE: Medical bills, insurance, pharmacy.
        ENTERTAINMENT: Streaming, events, hobbies.
        EDUCATION: Courses, books, certifications.
        SHOPPING: Clothing, electronics, personal items.
        OTHER: Anything that doesn't fit above.
    """

    SALARY = "salary"
    FREELANCE = "freelance"
    INVESTMENT = "investment"
    FOOD = "food"
    TRANSPORT = "transport"
    HOUSING = "housing"
    HEALTHCARE = "healthcare"
    ENTERTAINMENT = "entertainment"
    EDUCATION = "education"
    SHOPPING = "shopping"
    OTHER = "other"


class Transaction(Base):
    """ORM model representing a single financial record.

    Attributes:
        id: Auto-incremented primary key.
        user_id: FK to the owning user.
        amount: Positive monetary value (currency is assumed uniform).
        type: Income or expense classification.
        category: Budgeting category for grouping.
        date: Calendar date the transaction occurred.
        description: Optional free-text note.
        created_at: UTC timestamp of record insertion.
        updated_at: UTC timestamp of last modification.
        owner: Relationship back to the User.
    """

    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    amount: Mapped[float] = mapped_column(Float(precision=2), nullable=False)
    type: Mapped[TransactionType] = mapped_column(Enum(TransactionType), nullable=False)
    category: Mapped[TransactionCategory] = mapped_column(
        Enum(TransactionCategory), nullable=False
    )
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    owner: Mapped["User"] = relationship("User", back_populates="transactions")  # noqa: F821

    def __repr__(self) -> str:
        return (
            f"<Transaction id={self.id} type={self.type} "
            f"amount={self.amount} category={self.category}>"
        )
