from redis.asyncio import Redis

METRIC_CREATED = "metrics:reservations:created"
METRIC_CONFIRMED = "metrics:reservations:confirmed"
METRIC_CANCELLED = "metrics:reservations:cancelled"
METRIC_EXPIRED = "metrics:reservations:expired"


def reservation_ttl_key(reservation_id: str) -> str:
    return f"reservation:ttl:{reservation_id}"


class RedisGateway:
    def __init__(self, redis: Redis, ttl_seconds: int) -> None:
        self._redis = redis
        self._ttl_seconds = ttl_seconds

    async def set_reservation_ttl(self, reservation_id: str) -> None:
        await self._redis.set(
            reservation_ttl_key(reservation_id),
            "1",
            ex=self._ttl_seconds,
        )

    async def delete_reservation_ttl(self, reservation_id: str) -> None:
        await self._redis.delete(reservation_ttl_key(reservation_id))

    async def increment_metric(self, key: str) -> None:
        await self._redis.incr(key)

    async def get_metrics(self) -> dict[str, int]:
        keys = [METRIC_CREATED, METRIC_CONFIRMED, METRIC_CANCELLED, METRIC_EXPIRED]
        values = await self._redis.mget(keys)
        return {
            "created": int(values[0] or 0),
            "confirmed": int(values[1] or 0),
            "cancelled": int(values[2] or 0),
            "expired": int(values[3] or 0),
        }

    async def acquire_product_lock(self, product_id: str, timeout: int = 5) -> bool:
        return bool(
            await self._redis.set(f"lock:product:{product_id}", "1", nx=True, ex=timeout)
        )

    async def release_product_lock(self, product_id: str) -> None:
        await self._redis.delete(f"lock:product:{product_id}")
