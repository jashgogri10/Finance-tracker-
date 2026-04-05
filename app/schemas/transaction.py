"""Pydantic v2 schemas for Transaction request/response validation."""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.transaction import TransactionCategory, TransactionType


class TransactionBase(BaseModel):
    """Shared fields for all transaction schemas."""

    amount: float = Field(gt=0, description="Must be a positive number.")
    type: TransactionType
    category: TransactionCategory
    date: dt.date
    description: str | None = Field(default=None, max_length=500)


class TransactionCreate(TransactionBase):
    """Schema for creating a new financial record."""

    @field_validator("amount")
    @classmethod
    def round_amount(cls, v: float) -> float:
        """Round monetary amounts to 2 decimal places on input."""
        return round(v, 2)


class TransactionUpdate(BaseModel):
    """Schema for partially updating an existing transaction."""

    amount: float | None = Field(default=None, gt=0)
    type: TransactionType | None = None
    category: TransactionCategory | None = None
    date: dt.date | None = None
    description: str | None = Field(default=None, max_length=500)

    @field_validator("amount", mode="before")
    @classmethod
    def round_amount(cls, v: float | None) -> float | None:
        """Round amount to 2 decimal places if provided."""
        return round(v, 2) if v is not None else None


class TransactionResponse(TransactionBase):
    """Public representation of a stored transaction."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    created_at: dt.datetime
    updated_at: dt.datetime


class TransactionFilter(BaseModel):
    """Query-parameter schema for filtering the transactions list."""

    start_date: dt.date | None = None
    end_date: dt.date | None = None
    category: TransactionCategory | None = None
    type: TransactionType | None = None
    min_amount: float | None = Field(default=None, gt=0)
    max_amount: float | None = Field(default=None, gt=0)
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=50, ge=1, le=200)
