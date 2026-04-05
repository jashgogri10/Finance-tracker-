"""Pydantic v2 schemas for analytics response models."""

from pydantic import BaseModel, Field

from app.models.transaction import TransactionCategory


class CategoryBreakdown(BaseModel):
    """Aggregated spending/income for a single category.

    Attributes:
        category: The transaction category.
        total: Sum of all amounts in this category.
        count: Number of transactions in this category.
        percentage: Share of total income or total expenses (0–100).
    """

    category: TransactionCategory
    total: float = Field(ge=0)
    count: int = Field(ge=0)
    percentage: float = Field(ge=0, le=100)


class MonthlySummary(BaseModel):
    """Aggregated financial snapshot for a single calendar month.

    Attributes:
        year: Calendar year.
        month: Calendar month (1–12).
        total_income: Sum of all income transactions.
        total_expenses: Sum of all expense transactions.
        net_balance: total_income - total_expenses.
        transaction_count: Total number of records in the period.
    """

    year: int
    month: int = Field(ge=1, le=12)
    total_income: float = Field(ge=0)
    total_expenses: float = Field(ge=0)
    net_balance: float
    transaction_count: int = Field(ge=0)


class BalanceSummary(BaseModel):
    """High-level financial overview across all records.

    Attributes:
        total_income: Lifetime sum of income transactions.
        total_expenses: Lifetime sum of expense transactions.
        net_balance: total_income - total_expenses.
        transaction_count: Total number of stored records.
    """

    total_income: float = Field(ge=0)
    total_expenses: float = Field(ge=0)
    net_balance: float
    transaction_count: int = Field(ge=0)


class AnalyticsDashboard(BaseModel):
    """Analyst-level dashboard combining all analytics data.

    Attributes:
        balance: High-level balance summary.
        income_breakdown: Per-category breakdown of income.
        expense_breakdown: Per-category breakdown of expenses.
        monthly_summaries: Month-by-month financial history.
    """

    balance: BalanceSummary
    income_breakdown: list[CategoryBreakdown]
    expense_breakdown: list[CategoryBreakdown]
    monthly_summaries: list[MonthlySummary]
