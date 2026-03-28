import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base

# asyncpg driver → postgresql+asyncpg://
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@postgres:5432/customer_db"
).replace("postgresql://", "postgresql+asyncpg://")

# Async engine — handles a pool of non-blocking DB connections
engine = create_async_engine(DATABASE_URL, echo=False, pool_pre_ping=True)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,   # keep objects usable after commit
    class_=AsyncSession,
)

# Base class for all ORM models
Base = declarative_base()

async def get_db():
    """
    FastAPI dependency — yields an async DB session.
    'async with' ensures the session is always closed,
    even if an exception is raised.
    """
    async with AsyncSessionLocal() as session:
        yield session

