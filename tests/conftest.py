import pytest
import pytest_asyncio
from typing import AsyncGenerator

from httpx import AsyncClient, ASGITransport
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.main import app
from app.database import Base, get_db

# Use in-memory SQLite for speed.
# "check_same_thread=False" is required for SQLite to work with AsyncIO (multiple threads).
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


# --- SQLite Specific Hack ---
# By default, SQLite does NOT enforce Foreign Key constraints (ON DELETE CASCADE won't work).
# We must enable it manually for every connection.
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest_asyncio.fixture(scope="session")
async def engine():
    """
    Creates a single DB engine for the entire test session.
    StaticPool ensures that the in-memory DB state is shared across connections.
    """
    engine_instance = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False
    )

    # Create tables once
    async with engine_instance.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine_instance

    # Drop tables after all tests finish
    async with engine_instance.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine_instance.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(engine) -> AsyncGenerator[AsyncSession, None]:
    """
    Creates a fresh session for each test function.
    Rolls back changes after the test to keep tests isolated.
    """
    async_session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with async_session_factory() as session:
        # Begin a transaction
        await session.begin()

        yield session

        # Rollback everything after the test.
        # Note: With SQLite in-memory shared pool, explicit rollback is safer
        # to ensure clean state for the next test.
        await session.rollback()


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    HttpX AsyncClient that overrides the 'get_db' dependency.
    This forces the app to use our test database session instead of the real one.
    """

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    # ASGITransport connects directly to the FastAPI app without network overhead
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c

    # Clean up overrides
    app.dependency_overrides.clear()