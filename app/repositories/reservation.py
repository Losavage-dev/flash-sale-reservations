import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import OutboxEvent, Reservation
from app.domain.enums import ReservationStatus
from app.domain.exceptions import ConflictError, NotFoundError


class ReservationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        product_id: uuid.UUID,
        user_id: str,
        expires_at: datetime,
    ) -> Reservation:
        reservation = Reservation(
            product_id=product_id,
            user_id=user_id,
            status=ReservationStatus.ACTIVE.value,
            expires_at=expires_at,
        )
        self._session.add(reservation)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError(
                "ACTIVE_RESERVATION_EXISTS",
                "User already has an active reservation for this product",
            ) from exc
        await self._session.refresh(reservation)
        return reservation

    async def get_by_id(self, reservation_id: uuid.UUID) -> Reservation:
        reservation = await self._session.get(Reservation, reservation_id)
        if reservation is None:
            raise NotFoundError("Reservation not found")
        return reservation

    async def list_filtered(
        self,
        user_id: str | None,
        status: str | None,
        offset: int,
        limit: int,
    ) -> tuple[list[Reservation], int]:
        query = select(Reservation)
        count_query = select(func.count()).select_from(Reservation)

        if user_id is not None:
            query = query.where(Reservation.user_id == user_id)
            count_query = count_query.where(Reservation.user_id == user_id)
        if status is not None:
            query = query.where(Reservation.status == status)
            count_query = count_query.where(Reservation.status == status)

        query = query.order_by(Reservation.created_at.desc()).offset(offset).limit(limit)

        items = list((await self._session.execute(query)).scalars().all())
        total = (await self._session.execute(count_query)).scalar_one()
        return items, total

    async def update_status(
        self,
        reservation: Reservation,
        new_status: ReservationStatus,
    ) -> Reservation:
        if reservation.status != ReservationStatus.ACTIVE.value:
            raise ConflictError(
                "INVALID_STATUS_TRANSITION",
                f"Cannot transition from {reservation.status} to {new_status.value}",
            )
        reservation.status = new_status.value
        await self._session.flush()
        return reservation

    async def find_expired_active(self, now: datetime | None = None) -> list[Reservation]:
        now = now or datetime.now(timezone.utc)
        result = await self._session.execute(
            select(Reservation).where(
                Reservation.status == ReservationStatus.ACTIVE.value,
                Reservation.expires_at <= now,
            )
        )
        return list(result.scalars().all())

    async def expire_reservation(self, reservation_id: uuid.UUID) -> Reservation | None:
        result = await self._session.execute(
            update(Reservation)
            .where(
                Reservation.id == reservation_id,
                Reservation.status == ReservationStatus.ACTIVE.value,
            )
            .values(status=ReservationStatus.EXPIRED.value)
            .returning(Reservation)
        )
        return result.scalar_one_or_none()

    async def create_outbox_event(self, event_type: str, payload: dict) -> OutboxEvent:
        event = OutboxEvent(event_type=event_type, payload=payload)
        self._session.add(event)
        await self._session.flush()
        return event
