import asyncio
import sys
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import Settings, settings
from app.db.base import Base
from app.main import create_app

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


def _database_url() -> str:
    if sys.platform == "win32":
        return "postgresql+psycopg://flash:flash@127.0.0.1:5433/flashsale"
    return settings.database_url


def _redis_url() -> str:
    if sys.platform == "win32":
        return "redis://127.0.0.1:6379/0"
    return settings.redis_url


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    return Settings(
        database_url=_database_url(),
        redis_url=_redis_url(),
        reservation_ttl_seconds=settings.reservation_ttl_seconds,
        expire_sync_interval_seconds=settings.expire_sync_interval_seconds,
    )


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def engine(test_settings: Settings):
    connect_args = {"ssl": False} if "asyncpg" in test_settings.database_url else {}
    eng = create_async_engine(
        test_settings.database_url,
        poolclass=NullPool,
        connect_args=connect_args,
    )
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture(loop_scope="session")
async def session_factory(engine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest_asyncio.fixture(autouse=True, loop_scope="session")
async def clean_db(session_factory: async_sessionmaker[AsyncSession], test_settings: Settings):
    async with session_factory() as session:
        await session.execute(
            text("TRUNCATE outbox_events, reservations, products RESTART IDENTITY CASCADE")
        )
        await session.commit()
    redis = Redis.from_url(test_settings.redis_url, decode_responses=True)
    await redis.flushdb()
    await redis.aclose()


@pytest_asyncio.fixture(loop_scope="session")
async def client() -> AsyncIterator[AsyncClient]:
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
