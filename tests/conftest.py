"""Pytest configuration and shared fixtures for the Finance Tracker test suite."""

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.security import create_access_token
from app.crud.user import create_user
from app.database import Base, get_db
from app.main import app
from app.models.user import UserRole
from app.schemas.user import UserCreate

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

_test_engine = create_async_engine(
    TEST_DATABASE_URL, connect_args={"check_same_thread": False}, future=True
)

_TestSessionLocal = async_sessionmaker(
    bind=_test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create tables, yield a fresh session, then drop tables after each test."""
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with _TestSessionLocal() as session:
        yield session

    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Provide a test HTTP client with the DB dependency overridden."""

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def viewer_user(db_session: AsyncSession):
    """Create and persist a Viewer-role user."""
    return await create_user(
        db_session,
        UserCreate(
            email="viewer@test.com",
            password="password123",
            full_name="Test Viewer",
            role=UserRole.VIEWER,
        ),
    )


@pytest_asyncio.fixture
async def analyst_user(db_session: AsyncSession):
    """Create and persist an Analyst-role user."""
    return await create_user(
        db_session,
        UserCreate(
            email="analyst@test.com",
            password="password123",
            full_name="Test Analyst",
            role=UserRole.ANALYST,
        ),
    )


@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession):
    """Create and persist an Admin-role user."""
    return await create_user(
        db_session,
        UserCreate(
            email="admin@test.com",
            password="password123",
            full_name="Test Admin",
            role=UserRole.ADMIN,
        ),
    )


def auth_headers(user) -> dict[str, str]:
    """Build the Authorization bearer header for a given user."""
    token = create_access_token({"sub": str(user.id), "role": user.role.value})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def viewer_headers(viewer_user) -> dict[str, str]:
    """Return auth headers for the Viewer user."""
    return auth_headers(viewer_user)


@pytest.fixture
def analyst_headers(analyst_user) -> dict[str, str]:
    """Return auth headers for the Analyst user."""
    return auth_headers(analyst_user)


@pytest.fixture
def admin_headers(admin_user) -> dict[str, str]:
    """Return auth headers for the Admin user."""
    return auth_headers(admin_user)
