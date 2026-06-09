"""Async SQLAlchemy database setup with connection pooling."""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool
from config import get_settings

settings = get_settings()

# SQLite requires NullPool under async — it does not support connection pooling.
# pool_pre_ping and pool_recycle are pool-level options and must not be passed
# when poolclass=NullPool is set (they are meaningless and SQLAlchemy will warn).
is_sqlite = settings.DATABASE_URL.startswith("sqlite")

if is_sqlite:
    engine_kwargs: dict = {
        "echo": settings.DEBUG,
        "poolclass": NullPool,
        # connect_args: check_same_thread=False is required for SQLite + async
        "connect_args": {"check_same_thread": False},
    }
else:
    engine_kwargs = {
        "echo": settings.DEBUG,
        "pool_pre_ping": True,
        "pool_recycle": 300,
        "pool_size": 20,
        "max_overflow": 0,
    }

engine = create_async_engine(settings.DATABASE_URL, **engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

Base = declarative_base()

async def get_db():
    """Dependency: yield DB session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

async def init_db():
    """Create all tables on startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
