#!/usr/bin/env python3
"""Database seeder: populates the database with realistic dummy finance data.

Usage::

    python scripts/seed.py

Creates three users (admin, analyst, viewer) and ~60 transactions spread across
the last 6 months, covering multiple categories and types.
"""

import asyncio
import random
import sys
from datetime import date, timedelta
from pathlib import Path

# Allow running from the project root
sys.path.append(str(Path(__file__).resolve().parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.crud.transaction import create_transaction
from app.crud.user import create_user, get_user_by_email
from app.database import Base
from app.models.transaction import TransactionCategory, TransactionType
from app.models.user import UserRole
from app.schemas.transaction import TransactionCreate
from app.schemas.user import UserCreate

# --------------------------------------------------------------------------- #
#  Seed data definitions
# --------------------------------------------------------------------------- #

USERS: list[UserCreate] = [
    UserCreate(
        email="admin@financeapp.com",
        password="Admin@secure1",
        full_name="Alice Admin",
        role=UserRole.ADMIN,
    ),
    UserCreate(
        email="analyst@financeapp.com",
        password="Analyst@secure1",
        full_name="Bob Analyst",
        role=UserRole.ANALYST,
    ),
    UserCreate(
        email="viewer@financeapp.com",
        password="Viewer@secure1",
        full_name="Carol Viewer",
        role=UserRole.VIEWER,
    ),
]

INCOME_TEMPLATES: list[dict] = [
    {"amount": 8500.00, "category": TransactionCategory.SALARY, "description": "Monthly salary"},
    {"amount": 1200.00, "category": TransactionCategory.FREELANCE, "description": "Web consulting project"},
    {"amount": 350.00, "category": TransactionCategory.INVESTMENT, "description": "Dividend payout"},
    {"amount": 650.00, "category": TransactionCategory.FREELANCE, "description": "Logo design contract"},
    {"amount": 500.00, "category": TransactionCategory.INVESTMENT, "description": "Stock sale profit"},
]

EXPENSE_TEMPLATES: list[dict] = [
    {"amount": 1500.00, "category": TransactionCategory.HOUSING, "description": "Monthly rent"},
    {"amount": 120.00, "category": TransactionCategory.FOOD, "description": "Weekly groceries"},
    {"amount": 45.00, "category": TransactionCategory.FOOD, "description": "Restaurant dinner"},
    {"amount": 80.00, "category": TransactionCategory.TRANSPORT, "description": "Monthly bus pass"},
    {"amount": 55.00, "category": TransactionCategory.ENTERTAINMENT, "description": "Streaming subscriptions"},
    {"amount": 200.00, "category": TransactionCategory.HEALTHCARE, "description": "Doctor's appointment"},
    {"amount": 350.00, "category": TransactionCategory.SHOPPING, "description": "Clothing purchase"},
    {"amount": 99.00, "category": TransactionCategory.EDUCATION, "description": "Online course"},
    {"amount": 30.00, "category": TransactionCategory.TRANSPORT, "description": "Fuel top-up"},
    {"amount": 15.00, "category": TransactionCategory.FOOD, "description": "Coffee shop"},
    {"amount": 180.00, "category": TransactionCategory.UTILITIES, "description": "Electricity bill"}
    if hasattr(TransactionCategory, "UTILITIES")
    else {"amount": 180.00, "category": TransactionCategory.HOUSING, "description": "Electricity bill"},
]


def _random_date_in_last_n_months(n_months: int = 6) -> date:
    """Generate a random date within the last N months.

    Args:
        n_months: Number of past months to draw from.

    Returns:
        A random date object.
    """
    days_back = random.randint(0, n_months * 30)
    return date.today() - timedelta(days=days_back)


# --------------------------------------------------------------------------- #
#  Seeder logic
# --------------------------------------------------------------------------- #

async def seed() -> None:
    """Run the full database seeding procedure."""
    engine = create_async_engine(settings.DATABASE_URL, echo=False, future=True)
    SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with SessionLocal() as session:
        print("🌱 Seeding users...")
        created_users = []
        for user_data in USERS:
            existing = await get_user_by_email(session, user_data.email)
            if existing:
                print(f"   ⚠️  User {user_data.email} already exists, skipping.")
                created_users.append(existing)
            else:
                user = await create_user(session, user_data)
                await session.commit()
                created_users.append(user)
                print(f"   ✅ Created {user.role.value}: {user.email}")

        print("\n💰 Seeding transactions...")
        total_created = 0
        for user in created_users:
            # 2 income + 4 expense transactions per month for 6 months
            for _ in range(12):  # ~2 income records
                template = random.choice(INCOME_TEMPLATES)
                amount = round(template["amount"] * random.uniform(0.85, 1.15), 2)
                await create_transaction(
                    session,
                    TransactionCreate(
                        amount=amount,
                        type=TransactionType.INCOME,
                        category=template["category"],
                        date=_random_date_in_last_n_months(),
                        description=template["description"],
                    ),
                    user_id=user.id,
                )
                total_created += 1

            for _ in range(30):  # ~5 expense records per month
                template = random.choice(EXPENSE_TEMPLATES)
                amount = round(template["amount"] * random.uniform(0.90, 1.10), 2)
                await create_transaction(
                    session,
                    TransactionCreate(
                        amount=amount,
                        type=TransactionType.EXPENSE,
                        category=template["category"],
                        date=_random_date_in_last_n_months(),
                        description=template["description"],
                    ),
                    user_id=user.id,
                )
                total_created += 1

        await session.commit()
        print(f"   ✅ Created {total_created} transactions across {len(created_users)} users.\n")

    await engine.dispose()
    print("✨ Database seeded successfully!\n")
    print("Credentials:")
    print("  Admin   → admin@financeapp.com    / Admin@secure1")
    print("  Analyst → analyst@financeapp.com  / Analyst@secure1")
    print("  Viewer  → viewer@financeapp.com   / Viewer@secure1")


if __name__ == "__main__":
    asyncio.run(seed())
