from collections.abc import AsyncIterator

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings
from app.db.base import Base
from app.main import create_app


@pytest_asyncio.fixture(scope="session")
def test_settings() -> Settings:
    return Settings(
        database_url="postgresql+asyncpg://flash:flash@localhost:5432/flashsale",
        redis_url="redis://localhost:6379/0",
        reservation_ttl_seconds=300,
    )


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def engine(test_settings: Settings):
    eng = create_async_engine(test_settings.database_url, pool_pre_ping=True)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def session_factory(engine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest_asyncio.fixture(autouse=True)
async def clean_db(session_factory: async_sessionmaker[AsyncSession]):
    async with session_factory() as session:
        await session.execute(
            text("TRUNCATE outbox_events, reservations, products RESTART IDENTITY CASCADE")
        )
        await session.commit()
    redis = Redis.from_url("redis://localhost:6379/0", decode_responses=True)
    await redis.flushdb()
    await redis.aclose()


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
