# core/database.py

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from config.settings import settings

# Modify the URL to use the asyncpg driver (KISS: handled seamlessly here rather than in the .env)
async_db_url = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

# Create the async SQLAlchemy engine
engine = create_async_engine(
    async_db_url,
    echo=(settings.ENV == "local"),
    pool_size=20,
    max_overflow=10
)

# Configure the AsyncSession factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

async def get_db() -> AsyncSession:
    """
    FastAPI dependency generator.
    Safely yields a database session and ensures teardown after the request completes.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()