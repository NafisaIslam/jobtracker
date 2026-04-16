"""Test fixtures.

Strategy: each test runs against a real Postgres (in Docker) but inside a
SAVEPOINT that is rolled back at teardown. This gives full isolation without
re-creating the schema for every test (fast).

The DB URL points to a separate test database to avoid clobbering dev data.
Set TEST_DATABASE_URL in CI/local; falls back to the dev DB with a `_test`
suffix.
"""

import os
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Configure test DB URL BEFORE importing the app.
TEST_DB_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/jobtracker_test",
)
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ["JWT_SECRET"] = "test-secret"
os.environ["JWT_REFRESH_SECRET"] = "test-refresh-secret"

from app.database import get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402

test_engine = create_async_engine(TEST_DB_URL, echo=False, pool_pre_ping=True)
TestSessionLocal = async_sessionmaker(
    bind=test_engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def _create_schema() -> AsyncIterator[None]:
    """Create all tables once per test session, drop at the end."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """Per-test session wrapped in an outer transaction that is rolled back.

    `join_transaction_mode="create_savepoint"` ensures each `session.commit()`
    issued by route code only releases a SAVEPOINT, leaving the outer
    transaction open so we can roll the whole test back at teardown.
    """
    async with test_engine.connect() as connection:
        trans = await connection.begin()
        session = AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            await session.close()
            await trans.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """HTTP client with the DB dependency overridden to use the test session."""

    async def _override_get_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = _override_get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient) -> dict[str, str]:
    """Register + log in a default user; return Authorization header dict."""
    await client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "password123", "full_name": "Test User"},
    )
    resp = await client.post(
        "/auth/login", json={"email": "user@example.com", "password": "password123"}
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_company_payload() -> dict:
    return {
        "name": "Acme GmbH",
        "website": "https://acme.example",
        "location": "Berlin",
        "notes": "Cool team",
    }


@pytest.fixture
def sample_application_payload() -> dict:
    return {
        "company_id": 1,  # set by tests after creating a company
        "role_title": "Junior Python Backend Developer",
        "source": "LinkedIn",
        "job_url": "https://example.com/job/1",
        "applied_date": "2026-04-15",
        "salary_min": 45000,
        "salary_max": 55000,
        "notes": "Referral from alumni",
    }
