from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# Create an asynchronous engine for PostgreSQL.
# echo=True logs all SQL queries to stdout (useful for debugging, disable in Prod).
# pool_pre_ping=True ensures the connection is valid before usage (prevents "connection closed" errors).
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=True,
    pool_pre_ping=True
)

# Async session factory.
# expire_on_commit=False is mandatory for async sessions to prevent
# "DetachedInstanceError" when accessing attributes after commit.
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)


class Base(DeclarativeBase):
    """
    Base class for all ORM models.
    Inheriting from DeclarativeBase (SQLAlchemy 2.0 style) automatically
    creates a registry for metadata.
    """
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for FastAPI that yields a database session.
    Ensures the session is closed after the request is processed.
    """
    async with AsyncSessionLocal() as session:
        yield session