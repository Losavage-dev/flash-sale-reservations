from collections.abc import AsyncIterator

from dishka import Provider, Scope, make_async_container, provide
from dishka.integrations.fastapi import FastapiProvider
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, settings
from app.infrastructure.redis_client import RedisGateway
from app.repositories.product import ProductRepository
from app.repositories.reservation import ReservationRepository
from app.services.product import ProductService
from app.services.reservation import ReservationService


class AppProvider(Provider):
    @provide(scope=Scope.APP)
    def get_settings(self) -> Settings:
        return settings

    @provide(scope=Scope.APP)
    async def get_redis_client(self, cfg: Settings) -> AsyncIterator[Redis]:
        client = Redis.from_url(cfg.redis_url, decode_responses=True)
        yield client
        await client.aclose()

    @provide(scope=Scope.APP)
    def get_session_factory(self, cfg: Settings) -> async_sessionmaker[AsyncSession]:
        engine = create_async_engine(cfg.database_url, pool_pre_ping=True)
        return async_sessionmaker(engine, expire_on_commit=False)

    @provide(scope=Scope.REQUEST)
    async def get_session(
        self, factory: async_sessionmaker[AsyncSession]
    ) -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    @provide(scope=Scope.REQUEST)
    def get_redis_gateway(self, redis: Redis, cfg: Settings) -> RedisGateway:
        return RedisGateway(redis, cfg.reservation_ttl_seconds)

    @provide(scope=Scope.REQUEST)
    def get_product_repo(self, session: AsyncSession) -> ProductRepository:
        return ProductRepository(session)

    @provide(scope=Scope.REQUEST)
    def get_reservation_repo(self, session: AsyncSession) -> ReservationRepository:
        return ReservationRepository(session)

    @provide(scope=Scope.REQUEST)
    def get_product_service(self, repo: ProductRepository) -> ProductService:
        return ProductService(repo)

    @provide(scope=Scope.REQUEST)
    def get_reservation_service(
        self,
        reservation_repo: ReservationRepository,
        product_repo: ProductRepository,
        redis: RedisGateway,
        cfg: Settings,
    ) -> ReservationService:
        return ReservationService(reservation_repo, product_repo, redis, cfg)


def create_container():
    return make_async_container(AppProvider(), FastapiProvider())
