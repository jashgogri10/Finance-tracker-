"""Finance service: transaction management and analytics calculations.

All business logic, including aggregation math and role-gated data,
lives in this module — never in route handlers.
"""

from collections import defaultdict
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.transaction import Transaction, TransactionType
from app.models.user import User, UserRole
from app.schemas.analytics import (
    AnalyticsDashboard,
    BalanceSummary,
    CategoryBreakdown,
    MonthlySummary,
)
from app.schemas.transaction import (
    TransactionCreate,
    TransactionFilter,
    TransactionResponse,
    TransactionUpdate,
)


class FinanceService:
    """Orchestrates all financial record and analytics operations.

    Role-awareness is embedded here:
    - **Viewer**: can only read/write their own transactions.
    - **Analyst**: can read all transactions and access advanced analytics.
    - **Admin**: full read/write access across all users.
    """

    def __init__(self, db: AsyncSession, current_user: User) -> None:
        """Initialise the service with session and acting user context.

        Args:
            db: Active async SQLAlchemy session.
            current_user: The authenticated user performing the request.
        """
        self._db = db
        self._user = current_user

    # ------------------------------------------------------------------ #
    #  TRANSACTION CRUD
    # ------------------------------------------------------------------ #

    async def list_transactions(
        self, filters: TransactionFilter
    ) -> list[TransactionResponse]:
        """Return a filtered list of transactions scoped by role.

        Viewers and Analysts only see their own records.
        Admins can see records across all users.

        Args:
            filters: Validated query-parameter filter/pagination object.

        Returns:
            A list of TransactionResponse schemas.
        """
        scope_user_id = (
            None if self._user.role == UserRole.ADMIN else self._user.id
        )
        transactions = await crud.get_transactions(
            self._db, filters, user_id=scope_user_id
        )
        return [TransactionResponse.model_validate(t) for t in transactions]

    async def create_transaction(
        self, payload: TransactionCreate
    ) -> TransactionResponse:
        """Create a new financial record owned by the current user.

        Args:
            payload: Validated transaction creation schema.

        Returns:
            The created TransactionResponse.
        """
        transaction = await crud.create_transaction(self._db, payload, self._user.id)
        return TransactionResponse.model_validate(transaction)

    async def get_transaction(self, transaction_id: int) -> TransactionResponse:
        """Fetch a single transaction, enforcing ownership or admin access.

        Args:
            transaction_id: PK of the transaction to retrieve.

        Returns:
            The TransactionResponse schema.

        Raises:
            NotFoundError: If the transaction does not exist.
            ForbiddenError: If a non-Admin user attempts to access another
                           user's record.
        """
        transaction = await self._fetch_and_authorize(transaction_id, write=False)
        return TransactionResponse.model_validate(transaction)

    async def update_transaction(
        self, transaction_id: int, payload: TransactionUpdate
    ) -> TransactionResponse:
        """Partially update a transaction, enforcing ownership.

        Args:
            transaction_id: PK of the transaction to update.
            payload: Partial update schema.

        Returns:
            The updated TransactionResponse.

        Raises:
            NotFoundError: If the transaction does not exist.
            ForbiddenError: If the user does not own the record.
        """
        transaction = await self._fetch_and_authorize(transaction_id, write=True)
        updated = await crud.update_transaction(self._db, transaction, payload)
        return TransactionResponse.model_validate(updated)

    async def delete_transaction(self, transaction_id: int) -> None:
        """Delete a transaction, enforcing Admin-only or ownership rules.

        Args:
            transaction_id: PK of the transaction to delete.

        Raises:
            NotFoundError: If the transaction does not exist.
            ForbiddenError: If a Viewer or Analyst attempts deletion.
        """
        if self._user.role == UserRole.VIEWER:
            raise ForbiddenError("Viewers are not permitted to delete transactions.")
        transaction = await self._fetch_and_authorize(transaction_id, write=True)
        await crud.delete_transaction(self._db, transaction)

    # ------------------------------------------------------------------ #
    #  ANALYTICS  (Analyst + Admin only)
    # ------------------------------------------------------------------ #

    async def get_balance_summary(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> BalanceSummary:
        """Calculate net balance across all accessible transactions.

        Args:
            start_date: Optional inclusive lower date bound.
            end_date: Optional inclusive upper date bound.

        Returns:
            A BalanceSummary with totals and net balance.
        """
        self._require_analyst()
        transactions = await crud.get_transactions_for_analytics(
            self._db,
            user_id=None if self._user.role == UserRole.ADMIN else self._user.id,
            start_date=start_date,
            end_date=end_date,
        )
        return self._compute_balance(transactions)

    async def get_category_breakdown(
        self,
        transaction_type: TransactionType,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[CategoryBreakdown]:
        """Aggregate transaction totals grouped by category.

        Args:
            transaction_type: Filter to either INCOME or EXPENSE records.
            start_date: Optional inclusive lower date bound.
            end_date: Optional inclusive upper date bound.

        Returns:
            A list of CategoryBreakdown items sorted by total descending.
        """
        self._require_analyst()
        transactions = await crud.get_transactions_for_analytics(
            self._db,
            user_id=None if self._user.role == UserRole.ADMIN else self._user.id,
            start_date=start_date,
            end_date=end_date,
        )
        filtered = [t for t in transactions if t.type == transaction_type]
        return self._compute_category_breakdown(filtered)

    async def get_monthly_summaries(
        self,
        year: int | None = None,
    ) -> list[MonthlySummary]:
        """Produce month-by-month income, expense, and net balance summaries.

        Args:
            year: Optional year filter; if omitted, returns all years.

        Returns:
            A list of MonthlySummary items sorted chronologically.
        """
        self._require_analyst()
        transactions = await crud.get_transactions_for_analytics(
            self._db,
            user_id=None if self._user.role == UserRole.ADMIN else self._user.id,
        )
        if year:
            transactions = [t for t in transactions if t.date.year == year]
        return self._compute_monthly_summaries(transactions)

    async def get_full_dashboard(self) -> AnalyticsDashboard:
        """Return a comprehensive analytics dashboard (Analyst/Admin only).

        Returns:
            An AnalyticsDashboard combining balance, breakdowns, and monthly data.
        """
        self._require_analyst()
        transactions = await crud.get_transactions_for_analytics(
            self._db,
            user_id=None if self._user.role == UserRole.ADMIN else self._user.id,
        )
        income_txns = [t for t in transactions if t.type == TransactionType.INCOME]
        expense_txns = [t for t in transactions if t.type == TransactionType.EXPENSE]

        return AnalyticsDashboard(
            balance=self._compute_balance(transactions),
            income_breakdown=self._compute_category_breakdown(income_txns),
            expense_breakdown=self._compute_category_breakdown(expense_txns),
            monthly_summaries=self._compute_monthly_summaries(transactions),
        )

    # ------------------------------------------------------------------ #
    #  Private helpers
    # ------------------------------------------------------------------ #

    async def _fetch_and_authorize(
        self, transaction_id: int, *, write: bool
    ) -> Transaction:
        """Retrieve a transaction and verify the acting user has access.

        Args:
            transaction_id: PK of the target transaction.
            write: True if the operation mutates the record (PUT/DELETE).

        Returns:
            The authorised Transaction ORM instance.

        Raises:
            NotFoundError: If the record does not exist.
            ForbiddenError: If the user is not the owner (and not an Admin).
        """
        transaction = await crud.get_transaction_by_id(self._db, transaction_id)
        if not transaction:
            raise NotFoundError("Transaction")

        is_owner = transaction.user_id == self._user.id
        is_admin = self._user.role == UserRole.ADMIN

        if not is_owner and not is_admin:
            raise ForbiddenError("You do not have access to this transaction.")

        if write and self._user.role == UserRole.ANALYST:
            raise ForbiddenError("Analysts have read-only access to transactions.")

        return transaction

    def _require_analyst(self) -> None:
        """Guard analytics methods to Analyst and Admin roles only.

        Raises:
            ForbiddenError: If the current user is a Viewer.
        """
        if self._user.role == UserRole.VIEWER:
            raise ForbiddenError(
                "Analytics endpoints require at least the Analyst role."
            )

    @staticmethod
    def _compute_balance(transactions: list[Transaction]) -> BalanceSummary:
        """Aggregate transactions into a high-level balance summary.

        Args:
            transactions: All transactions to include.

        Returns:
            A BalanceSummary with total income, expenses, and net balance.
        """
        total_income = sum(
            t.amount for t in transactions if t.type == TransactionType.INCOME
        )
        total_expenses = sum(
            t.amount for t in transactions if t.type == TransactionType.EXPENSE
        )
        return BalanceSummary(
            total_income=round(total_income, 2),
            total_expenses=round(total_expenses, 2),
            net_balance=round(total_income - total_expenses, 2),
            transaction_count=len(transactions),
        )

    @staticmethod
    def _compute_category_breakdown(
        transactions: list[Transaction],
    ) -> list[CategoryBreakdown]:
        """Aggregate a filtered transaction list into per-category totals.

        Args:
            transactions: Pre-filtered transactions (single type).

        Returns:
            A list of CategoryBreakdown items sorted by total descending.
        """
        totals: dict[str, float] = defaultdict(float)
        counts: dict[str, int] = defaultdict(int)

        for txn in transactions:
            totals[txn.category.value] += txn.amount
            counts[txn.category.value] += 1

        grand_total = sum(totals.values()) or 1.0  # Prevent division by zero

        return sorted(
            [
                CategoryBreakdown(
                    category=cat,
                    total=round(total, 2),
                    count=counts[cat],
                    percentage=round((total / grand_total) * 100, 2),
                )
                for cat, total in totals.items()
            ],
            key=lambda x: x.total,
            reverse=True,
        )

    @staticmethod
    def _compute_monthly_summaries(
        transactions: list[Transaction],
    ) -> list[MonthlySummary]:
        """Build a chronological month-by-month financial summary.

        Args:
            transactions: All transactions to bucket into months.

        Returns:
            A list of MonthlySummary items sorted by year+month ascending.
        """
        monthly: dict[tuple[int, int], dict] = defaultdict(
            lambda: {"income": 0.0, "expenses": 0.0, "count": 0}
        )

        for txn in transactions:
            key = (txn.date.year, txn.date.month)
            if txn.type == TransactionType.INCOME:
                monthly[key]["income"] += txn.amount
            else:
                monthly[key]["expenses"] += txn.amount
            monthly[key]["count"] += 1

        return [
            MonthlySummary(
                year=year,
                month=month,
                total_income=round(data["income"], 2),
                total_expenses=round(data["expenses"], 2),
                net_balance=round(data["income"] - data["expenses"], 2),
                transaction_count=data["count"],
            )
            for (year, month), data in sorted(monthly.items())
        ]
