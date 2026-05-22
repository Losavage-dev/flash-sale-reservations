from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter

from app.api.schemas import MetricsResponse, SyncExpiredResponse
from app.infrastructure.redis_client import RedisGateway
from app.services.reservation import ReservationService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/sync-expired", response_model=SyncExpiredResponse)
@inject
async def sync_expired(service: FromDishka[ReservationService]) -> SyncExpiredResponse:
    count = await service.sync_expired()
    return SyncExpiredResponse(expired_count=count)


@router.get("/metrics", response_model=MetricsResponse)
@inject
async def get_metrics(redis: FromDishka[RedisGateway]) -> MetricsResponse:
    data = await redis.get_metrics()
    return MetricsResponse(**data)
