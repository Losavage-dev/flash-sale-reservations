from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, Query, status

from app.api.schemas import (
    ReservationCreate,
    ReservationListResponse,
    ReservationResponse,
)
from app.domain.enums import ReservationStatus
from app.services.reservation import ReservationService

router = APIRouter(prefix="/reservations", tags=["reservations"])


@router.post("", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED)
@inject
async def create_reservation(
    body: ReservationCreate,
    service: FromDishka[ReservationService],
) -> ReservationResponse:
    reservation = await service.create_reservation(body.product_id, body.user_id)
    return ReservationResponse.model_validate(reservation)


@router.get("/{reservation_id}", response_model=ReservationResponse)
@inject
async def get_reservation(
    reservation_id: UUID,
    service: FromDishka[ReservationService],
) -> ReservationResponse:
    reservation = await service.get_reservation(reservation_id)
    return ReservationResponse.model_validate(reservation)


@router.post("/{reservation_id}/confirm", response_model=ReservationResponse)
@inject
async def confirm_reservation(
    reservation_id: UUID,
    service: FromDishka[ReservationService],
) -> ReservationResponse:
    reservation = await service.confirm_reservation(reservation_id)
    return ReservationResponse.model_validate(reservation)


@router.post("/{reservation_id}/cancel", response_model=ReservationResponse)
@inject
async def cancel_reservation(
    reservation_id: UUID,
    service: FromDishka[ReservationService],
) -> ReservationResponse:
    reservation = await service.cancel_reservation(reservation_id)
    return ReservationResponse.model_validate(reservation)


@router.get("", response_model=ReservationListResponse)
@inject
async def list_reservations(
    service: FromDishka[ReservationService],
    user_id: str | None = None,
    status: ReservationStatus | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> ReservationListResponse:
    status_value = status.value if status else None
    items, total = await service.list_reservations(user_id, status_value, page, page_size)
    return ReservationListResponse(
        items=[ReservationResponse.model_validate(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
    )
