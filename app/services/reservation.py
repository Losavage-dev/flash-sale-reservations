import uuid
from datetime import datetime, timedelta, timezone

from app.config import Settings
from app.domain.enums import ReservationStatus
from app.domain.exceptions import ConflictError
from app.infrastructure.redis_client import (
    METRIC_CANCELLED,
    METRIC_CONFIRMED,
    METRIC_CREATED,
    METRIC_EXPIRED,
    RedisGateway,
)
from app.repositories.product import ProductRepository
from app.repositories.reservation import ReservationRepository


class ReservationService:
    OUTBOX_EVENT_TYPE = "reservation.confirmed"

    def __init__(
        self,
        reservation_repo: ReservationRepository,
        product_repo: ProductRepository,
        redis: RedisGateway,
        settings: Settings,
    ) -> None:
        self._reservations = reservation_repo
        self._products = product_repo
        self._redis = redis
        self._ttl = settings.reservation_ttl_seconds

    async def create_reservation(self, product_id: uuid.UUID, user_id: str):
        await self._products.get_by_id(product_id)

        lock_acquired = await self._redis.acquire_product_lock(str(product_id))
        if not lock_acquired:
            raise ConflictError("PRODUCT_BUSY", "Product is locked")

        try:
            decremented = await self._products.decrement_stock(product_id)
            if not decremented:
                raise ConflictError("INSUFFICIENT_STOCK", "Product is out of stock")

            expires_at = datetime.now(timezone.utc) + timedelta(seconds=self._ttl)
            try:
                reservation = await self._reservations.create(
                    product_id=product_id,
                    user_id=user_id,
                    expires_at=expires_at,
                )
            except ConflictError:
                await self._products.increment_stock(product_id)
                raise

            await self._redis.set_reservation_ttl(str(reservation.id))
            await self._redis.increment_metric(METRIC_CREATED)
            return reservation
        finally:
            await self._redis.release_product_lock(str(product_id))

    async def get_reservation(self, reservation_id: uuid.UUID):
        return await self._reservations.get_by_id(reservation_id)

    async def confirm_reservation(self, reservation_id: uuid.UUID):
        reservation = await self._reservations.get_by_id(reservation_id)
        if reservation.status != ReservationStatus.ACTIVE.value:
            raise ConflictError(
                "INVALID_STATUS_TRANSITION",
                f"Cannot confirm reservation in status {reservation.status}",
            )
        if reservation.expires_at <= datetime.now(timezone.utc):
            raise ConflictError("RESERVATION_EXPIRED", "Reservation has expired")

        reservation = await self._reservations.update_status(
            reservation, ReservationStatus.CONFIRMED
        )
        await self._reservations.create_outbox_event(
            self.OUTBOX_EVENT_TYPE,
            {
                "reservation_id": str(reservation.id),
                "product_id": str(reservation.product_id),
                "user_id": reservation.user_id,
                "confirmed_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        await self._redis.delete_reservation_ttl(str(reservation.id))
        await self._redis.increment_metric(METRIC_CONFIRMED)
        return reservation

    async def cancel_reservation(self, reservation_id: uuid.UUID):
        reservation = await self._reservations.get_by_id(reservation_id)
        reservation = await self._reservations.update_status(
            reservation, ReservationStatus.CANCELLED
        )
        await self._products.increment_stock(reservation.product_id)
        await self._redis.delete_reservation_ttl(str(reservation.id))
        await self._redis.increment_metric(METRIC_CANCELLED)
        return reservation

    async def list_reservations(
        self,
        user_id: str | None,
        status: str | None,
        page: int,
        page_size: int,
    ):
        offset = (page - 1) * page_size
        return await self._reservations.list_filtered(user_id, status, offset, page_size)

    async def sync_expired(self) -> int:
        expired_list = await self._reservations.find_expired_active()
        count = 0
        for reservation in expired_list:
            updated = await self._reservations.expire_reservation(reservation.id)
            if updated is None:
                continue
            await self._products.increment_stock(updated.product_id)
            await self._redis.delete_reservation_ttl(str(updated.id))
            await self._redis.increment_metric(METRIC_EXPIRED)
            count += 1
        return count
